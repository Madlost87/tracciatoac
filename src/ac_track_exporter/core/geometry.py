"""Mesh baking: triangulated, Blender-space source data -> KN5 mesh nodes.

This is pure Python so it can be unit-tested without Blender. The Blender
adapter is responsible only for producing a :class:`MeshSource` from an
evaluated (modifiers applied), triangulated temporary mesh.

Decisions: docs/decisions/0006-triangulation.md (triangulation happens in the
adapter on a temporary copy) and 0007-coordinate-conversion.md.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field

from . import coords
from .diagnostics import Report
from .model import MeshNode, Vec2, Vec3, Vertex

#: Indices are uint16 in KN5 (docs/kn5-format.md §6.3), so a mesh node can
#: address at most 65536 distinct vertices (0..65535).
MAX_VERTICES_PER_MESH = 65536

#: Rounding applied before vertex de-duplication so that floating-point noise
#: does not create duplicate vertices. Positions/normals/UVs: 1e-6. Tangents
#: only feed normal mapping and differ slightly between MikkTSpace and
#: per-triangle computation, so they are compared at 1e-3.
_DEDUP_DECIMALS = 6
_TANGENT_DECIMALS = 3


@dataclass(frozen=True)
class Corner:
    """One triangle corner (Blender "loop") in Blender local space."""

    vertex_index: int
    normal: Vec3
    uv: Vec2 | None = None
    tangent: Vec3 | None = None


@dataclass
class MeshSource:
    """Triangulated mesh data as extracted from Blender, still in Blender space."""

    name: str
    world_matrix: Sequence[Sequence[float]]
    positions: Sequence[Vec3]
    corners: Sequence[Corner]
    triangles: Sequence[tuple[int, int, int]]
    triangle_slots: Sequence[int]
    slot_materials: Sequence[str | None]
    has_uv: bool = True
    node_flags: dict[str, object] = field(default_factory=dict)


def bounding_sphere(positions: Sequence[Vec3]) -> tuple[Vec3, float]:
    """Centre of the AABB and the max distance from it (always encloses all points).

    Not the minimal sphere, but conservative and deterministic. Empty input
    yields a zero sphere at the origin.
    """
    if not positions:
        return ((0.0, 0.0, 0.0), 0.0)
    mins = [min(p[i] for p in positions) for i in range(3)]
    maxs = [max(p[i] for p in positions) for i in range(3)]
    c = ((mins[0] + maxs[0]) / 2.0, (mins[1] + maxs[1]) / 2.0, (mins[2] + maxs[2]) / 2.0)
    r = 0.0
    for p in positions:
        d = math.sqrt((p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2 + (p[2] - c[2]) ** 2)
        r = max(r, d)
    return (c, r)


def _key(v: Vertex) -> tuple[float, ...]:
    d = _DEDUP_DECIMALS
    return (
        round(v.position[0], d), round(v.position[1], d), round(v.position[2], d),
        round(v.normal[0], d), round(v.normal[1], d), round(v.normal[2], d),
        round(v.uv[0], d), round(v.uv[1], d),
        round(v.tangent[0], _TANGENT_DECIMALS),
        round(v.tangent[1], _TANGENT_DECIMALS),
        round(v.tangent[2], _TANGENT_DECIMALS),
    )


def _split_by_vertex_limit(
    vertices: list[Vertex], indices: list[int], limit: int
) -> list[tuple[list[Vertex], list[int]]]:
    """Greedy split of a triangle list into chunks with <= ``limit`` vertices each."""
    if len(vertices) <= limit:
        return [(vertices, indices)]
    chunks: list[tuple[list[Vertex], list[int]]] = []
    remap: dict[int, int] = {}
    cur_v: list[Vertex] = []
    cur_i: list[int] = []
    for t in range(0, len(indices), 3):
        tri = indices[t:t + 3]
        new = sum(1 for i in set(tri) if i not in remap)
        if len(remap) + new > limit:
            chunks.append((cur_v, cur_i))
            remap, cur_v, cur_i = {}, [], []
        for i in tri:
            if i not in remap:
                remap[i] = len(cur_v)
                cur_v.append(vertices[i])
            cur_i.append(remap[i])
    if cur_i:
        chunks.append((cur_v, cur_i))
    return chunks


def bake_mesh(
    src: MeshSource,
    material_lookup: dict[str, int],
    report: Report,
    max_vertices: int = MAX_VERTICES_PER_MESH,
) -> list[MeshNode]:
    """Convert one source mesh into one KN5 mesh node per (material, chunk).

    Output vertices are in AC world space (the MVP flattens the hierarchy, see
    docs/architecture.md §"Hierarchy"). Node names: the object name when a
    single node results, otherwise ``<name>_SUB<n>`` (ksEditor-like convention,
    certainty: low, see docs/kn5-format.md §8).
    """
    m = src.world_matrix
    try:
        nmat = coords.normal_matrix(m)
    except ValueError as exc:
        report.error("GEO_SINGULAR_TRANSFORM", str(exc), src.name)
        return []
    mirrored = coords.determinant3(m) < 0.0

    if len(src.triangles) != len(src.triangle_slots):
        raise ValueError(f"{src.name}: triangles and triangle_slots length differ")

    buckets: dict[int, tuple[list[Vertex], list[int], dict[tuple[float, ...], int]]] = {}
    for tri, slot in zip(src.triangles, src.triangle_slots, strict=True):
        if slot < 0 or slot >= len(src.slot_materials) or src.slot_materials[slot] is None:
            report.error("MAT_EMPTY_SLOT", f"triangle uses empty material slot {slot}", src.name)
            return []
        mat_name = src.slot_materials[slot]
        assert mat_name is not None
        if mat_name not in material_lookup:
            report.error("MAT_UNKNOWN", f"material '{mat_name}' is not exported", src.name)
            return []
        mat_idx = material_lookup[mat_name]
        verts, idx, seen = buckets.setdefault(mat_idx, ([], [], {}))
        order = (tri[0], tri[2], tri[1]) if mirrored else tri
        for ci in order:
            c = src.corners[ci]
            p_world = coords.transform_point(m, src.positions[c.vertex_index])
            n_world = coords.normalize(coords.transform_direction(nmat, c.normal))
            if c.tangent is not None:
                t_world = coords.normalize(coords.transform_direction(m, c.tangent), (1.0, 0.0, 0.0))
            else:
                t_world = (1.0, 0.0, 0.0)
            uv = coords.blender_to_ac_uv(c.uv) if c.uv is not None else (0.0, 0.0)
            v = Vertex(
                position=coords.blender_to_ac_vector(p_world),
                normal=coords.blender_to_ac_vector(n_world),
                uv=uv,
                tangent=coords.blender_to_ac_vector(t_world),
            )
            k = _key(v)
            if k not in seen:
                seen[k] = len(verts)
                verts.append(v)
            idx.append(seen[k])

    if mirrored:
        report.warning(
            "GEO_MIRRORED", "negative scale: triangle winding was reversed on export", src.name
        )
    if not src.has_uv:
        report.warning("GEO_NO_UV", "mesh has no UV map; UVs exported as (0,0)", src.name)

    parts: list[tuple[int, list[Vertex], list[int]]] = []
    for mat_idx in sorted(buckets):
        verts, idx, _ = buckets[mat_idx]
        chunks = _split_by_vertex_limit(verts, idx, max_vertices)
        if len(chunks) > 1:
            report.warning(
                "GEO_SPLIT",
                f"{len(verts)} vertices split into {len(chunks)} nodes (limit {max_vertices})",
                src.name,
            )
        parts.extend((mat_idx, cv, ci) for cv, ci in chunks)

    flags = dict(src.node_flags)
    nodes: list[MeshNode] = []
    for n, (mat_idx, verts, idx) in enumerate(parts):
        name = src.name if len(parts) == 1 else f"{src.name}_SUB{n}"
        node = MeshNode(name=name, vertices=verts, indices=idx, material_index=mat_idx)
        for key, value in flags.items():
            if not hasattr(node, key):
                raise ValueError(f"unknown mesh node flag '{key}'")
            setattr(node, key, value)
        node.bounding_sphere = bounding_sphere([v.position for v in verts])
        nodes.append(node)
    return nodes
