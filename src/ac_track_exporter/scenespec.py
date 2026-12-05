"""Procedural scene specification shared by generated tracks (demo ring, OSM roads).

A :class:`SceneSpec` is a small, Blender-independent description of meshes
(polygons + per-corner UVs, Blender space, Z up), helper empties and textures.
The same spec feeds two paths, which the Blender integration test compares:

* pure Python: :func:`scene_document` (MeshSource -> core.geometry.bake_mesh);
* Blender: ``scripts/build_scene_blend.py`` creates real objects, then the
  normal add-on adapter exports them.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass

from .core.coords import blender_matrix_to_kn5
from .core.diagnostics import Report
from .core.geometry import Corner, MeshSource, bake_mesh
from .core.model import DummyNode, Kn5Document, Texture, Vec2, Vec3
from .kn5.presets import ks_per_pixel
from .track.images import encode_png_rgba

IDENTITY_ROWS = ((1.0, 0.0, 0.0, 0.0), (0.0, 1.0, 0.0, 0.0), (0.0, 0.0, 1.0, 0.0), (0.0, 0.0, 0.0, 1.0))


@dataclass(frozen=True)
class SpecMesh:
    name: str
    material: str
    positions: list[Vec3]
    faces: list[tuple[int, ...]]
    face_uvs: list[tuple[Vec2, ...]]


@dataclass(frozen=True)
class SpecHelper:
    """Empty in Blender space. Convention H-ORIENT: local +Y = driving direction."""

    name: str
    location: Vec3
    rotation_z: float


@dataclass(frozen=True)
class SceneSpec:
    meshes: list[SpecMesh]
    helpers: list[SpecHelper]
    textures: dict[str, bytes]  # texture file name -> PNG
    material_textures: dict[str, str]  # material name -> texture file name


def _lcg(seed: int) -> Callable[[], int]:  # deterministic noise without `random` (stable across versions)
    state = seed

    def nxt() -> int:
        nonlocal state
        state = (1103515245 * state + 12345) & 0x7FFFFFFF
        return state >> 16

    return nxt


PROCEDURAL_TEXTURES = ("road", "grass", "wall")


def procedural_texture(kind: str, size: int = 64) -> bytes:
    """Original 64x64 PNG textures: asphalt noise, grass noise, red/white stripes."""
    rnd = _lcg({"road": 1, "grass": 2, "wall": 3}[kind])
    px = []
    for _y in range(size):
        for x in range(size):
            n = rnd() % 24
            if kind == "road":
                g = 70 + n
                px.append((g, g, g + 4, 255))
            elif kind == "grass":
                px.append((40 + n // 2, 110 + n, 35 + n // 3, 255))
            else:
                red = (x // (size // 4)) % 2 == 0
                px.append((200 + n, 30, 30, 255) if red else (235 + n // 3, 235 + n // 3, 235 + n // 3, 255))
    return encode_png_rgba(size, size, px)


def _sub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _cross(a: Vec3, b: Vec3) -> Vec3:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def triangle_tangent(p: tuple[Vec3, Vec3, Vec3], uv: tuple[Vec2, Vec2, Vec2]) -> Vec3:
    """Standard per-triangle tangent (direction of increasing U)."""
    e1, e2 = _sub(p[1], p[0]), _sub(p[2], p[0])
    du1, dv1 = uv[1][0] - uv[0][0], uv[1][1] - uv[0][1]
    du2, dv2 = uv[2][0] - uv[0][0], uv[2][1] - uv[0][1]
    det = du1 * dv2 - du2 * dv1
    if abs(det) < 1e-12:
        return (1.0, 0.0, 0.0)
    f = 1.0 / det
    return (f * (dv2 * e1[0] - dv1 * e2[0]), f * (dv2 * e1[1] - dv1 * e2[1]), f * (dv2 * e1[2] - dv1 * e2[2]))


def mesh_source(mesh: SpecMesh) -> MeshSource:
    """Fan-triangulate the spec faces into a MeshSource (flat normals)."""
    corners: list[Corner] = []
    tris: list[tuple[int, int, int]] = []
    for face, fuv in zip(mesh.faces, mesh.face_uvs, strict=True):
        for k in range(1, len(face) - 1):
            ids = (0, k, k + 1)
            p = (mesh.positions[face[0]], mesh.positions[face[k]], mesh.positions[face[k + 1]])
            uv = (fuv[0], fuv[k], fuv[k + 1])
            n = _cross(_sub(p[1], p[0]), _sub(p[2], p[0]))
            t = triangle_tangent(p, uv)
            base = len(corners)
            for i in ids:
                corners.append(Corner(face[i], n, fuv[i], t))
            tris.append((base, base + 1, base + 2))
    return MeshSource(
        name=mesh.name,
        world_matrix=IDENTITY_ROWS,
        positions=mesh.positions,
        corners=corners,
        triangles=tris,
        triangle_slots=[0] * len(tris),
        slot_materials=[mesh.material],
    )


def helper_matrix_rows(h: SpecHelper) -> tuple[tuple[float, ...], ...]:
    c, s = math.cos(h.rotation_z), math.sin(h.rotation_z)
    x, y, z = h.location
    return ((c, -s, 0.0, x), (s, c, 0.0, y), (0.0, 0.0, 1.0, z), (0.0, 0.0, 0.0, 1.0))


def scene_document(scene: SceneSpec, slug: str, report: Report | None = None) -> Kn5Document:
    report = report if report is not None else Report()
    textures = [Texture(name, data) for name, data in sorted(scene.textures.items())]
    mat_names = sorted(scene.material_textures)
    materials = [ks_per_pixel(m, scene.material_textures[m]) for m in mat_names]
    lookup = {m: i for i, m in enumerate(mat_names)}
    root = DummyNode(name=slug)
    for mesh in scene.meshes:
        root.children.extend(bake_mesh(mesh_source(mesh), lookup, report))
    for h in scene.helpers:
        root.children.append(DummyNode(h.name, blender_matrix_to_kn5(helper_matrix_rows(h))))
    return Kn5Document(root=root, textures=textures, materials=materials)
