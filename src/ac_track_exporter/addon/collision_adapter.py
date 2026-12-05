"""Invisible collision proxies (``1WALL_*``) for solid things a car can reach.

Policy (see docs/decisions/0015-grip-and-collisions.md):

* guardrails, parapets, stone/plaster walls, building fronts and event barriers that
  stand within ``REACH_M`` of the carriageway edge get a vertical wall following
  their road-facing side, 2 m stations, both faces;
* tree trunks and poles within ``TRUNK_REACH_M`` get a thin octagonal post;
* everything else (canopies, grass, vines, distant trees and buildings) has no collision.

The proxies are not rendered (KN5 ``renderable`` off, plus a fully transparent
alpha-tested material in case the flag is ignored); the detailed visual meshes keep
no physics, which keeps the collision mesh small and the car contact predictable.
"""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Callable
from typing import Any

import bpy

from ..core.model import Vec3
from ..geo.road_builder import _frames
from .vegetation_adapter import islands

REACH_M = 9.0
TRUNK_REACH_M = 7.0
STATION_M = 2.0
PROXY_PREFIX = "1WALL_proxy"

LINEAR = ("SCENERY_surveyed_guardrail", "SCENERY_drystone_wall", "SCENERY_sample_stone", "SCENERY_sample_plaster",
          "SCENERY_sample_concrete", "SCENERY_sample_steel", "CONTEXT_walls", "CONTEXT_concrete",
          "SCENERY_START_barrier", "SCENERY_FINISH_barrier", "SCENERY_Mizzole_bar_front",
          "SCENERY_Mizzole_courtyard_wall", "CONTEXT_church_body", "SCENERY_fence_", "SCENERY_props_heavy")
BUILDING_SUFFIXES = ("facades", "facades_cream", "facades_rose", "facades_warm", "avorio", "bianco_calce",
                     "giallo_paglia", "grigio_calcare", "ocra", "rosa_antico", "sabbia", "salvia",
                     "terracotta_chiara", "tortora")
POSTS = ("SCENERY_impostor_trees_", "SCENERY_sample_tree", "SCENERY_pole", "SCENERY_sample_poles",
         "SCENERY_START_pillar", "SCENERY_FINISH_pillar", "SCENERY_cypress")


def collision_proxies(
    points: list[Vec3],
    widths: tuple[float, ...],
    nearest: Callable[[float, float, float], tuple[float, float, int]],
) -> dict[str, Any]:
    frames = _frames(points, False)
    arc = [0.0]
    for a, b in zip(points, points[1:], strict=False):
        arc.append(arc[-1] + math.dist(a[:2], b[:2]))
    linear_names = [o.name for o in bpy.context.scene.objects if o.type == "MESH" and (
        o.name.startswith(LINEAR) or o.name.removeprefix("CONTEXT_") in BUILDING_SUFFIXES)]

    # (side, station bin) -> [closest |lateral|, min z, max z]; per object family so
    # separate things do not merge into one wall.
    bins: dict[tuple[str, int, int], list[float]] = {}
    for name in linear_names:
        obj = bpy.data.objects[name]
        family = name.split("_")[1] if name.startswith("SCENERY_") else "building"
        m = obj.matrix_world
        for v in obj.data.vertices:
            p = m @ v.co
            distance, _, j = nearest(p.x, p.y, REACH_M + 12)
            if distance == math.inf or distance > widths[j] / 2 + REACH_M:
                continue
            c, (t, n) = points[j], frames[j]
            dx, dy = p.x - c[0], p.y - c[1]
            lateral = dx * n[0] + dy * n[1]
            along = arc[j] + dx * t[0] + dy * t[1]
            if abs(lateral) < widths[j] / 2 + 0.3:
                continue  # never inside the carriageway (overhead banners, arches)
            side = 1 if lateral > 0 else -1
            key = (family, side, int(along // STATION_M))
            b = bins.get(key)
            if b is None:
                bins[key] = [abs(lateral), p.z, p.z]
            else:
                b[0], b[1], b[2] = min(b[0], abs(lateral)), min(b[1], p.z), max(b[2], p.z)

    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int, int]] = []

    def station_point(s: float, side: int, lateral: float) -> tuple[float, float]:
        k = max(0, min(len(arc) - 2, _bisect(arc, s)))
        f = (s - arc[k]) / max(1e-6, arc[k + 1] - arc[k])
        (x0, y0, _), (x1, y1, _) = points[k][:3], points[k + 1][:3]
        (_, n0), (_, n1) = frames[k], frames[k + 1]
        nx, ny = n0[0] + (n1[0] - n0[0]) * f, n0[1] + (n1[1] - n0[1]) * f
        norm = math.hypot(nx, ny) or 1.0
        return (x0 + (x1 - x0) * f + nx / norm * side * lateral,
                y0 + (y1 - y0) * f + ny / norm * side * lateral)

    walls = 0
    runs: dict[tuple[str, int], list[int]] = defaultdict(list)
    for family, side, station in bins:
        runs[family, side].append(station)
    for (family, side), stations in runs.items():
        stations.sort()
        chain: list[int] = []
        for st in stations + [None]:  # type: ignore[list-item]
            if st is not None and (not chain or st - chain[-1] <= 1):
                chain.append(st)
                continue
            if chain:
                cols = []
                for k in chain:
                    lat, z0, z1 = bins[family, side, k]
                    top = max(z1, z0 + 1.0) if family != "building" else z0 + 3.5
                    for s in (k * STATION_M, (k + 1) * STATION_M):
                        cols.append((station_point(s, side, lat), z0 - 0.5, top))
                for (pa, a0, a1), (pb, b0, b1) in zip(cols, cols[1:], strict=False):
                    if math.dist(pa, pb) < 0.05:
                        continue
                    first = len(verts)
                    verts.extend([(pa[0], pa[1], a0), (pb[0], pb[1], b0), (pb[0], pb[1], b1), (pa[0], pa[1], a1)])
                    faces.append((first, first + 1, first + 2, first + 3))
                    faces.append((first + 3, first + 2, first + 1, first))
                walls += len(chain)
            chain = [st] if st is not None else []

    # Trunks and poles close to the road: octagonal posts, 0.3 m radius, 3 m tall.
    posts = 0
    seen: set[tuple[int, int]] = set()
    for obj in list(bpy.context.scene.objects):
        if obj.type != "MESH" or not obj.name.startswith(POSTS):
            continue
        for lo, hi in islands(obj):
            x, y = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
            cell = (round(x * 2), round(y * 2))  # the two cards of one X plant share a centre
            if cell in seen:
                continue
            seen.add(cell)
            distance, _, j = nearest(x, y, TRUNK_REACH_M + 12)
            if distance == math.inf or distance > widths[j] / 2 + TRUNK_REACH_M:
                continue
            if obj.name.startswith(("SCENERY_impostor_trees_", "SCENERY_sample_tree")) and hi.z - lo.z < 2.5:
                continue  # orchard saplings and shrubs: no collision
            radius = 0.3 if "pillar" not in obj.name else 0.15
            first = len(verts)
            for z in (lo.z - 0.3, lo.z + 3.0):
                verts.extend((x + radius * math.cos(a * math.tau / 8), y + radius * math.sin(a * math.tau / 8), z)
                             for a in range(8))
            for a in range(8):
                b = (a + 1) % 8
                faces.append((first + a, first + b, first + b + 8, first + a + 8))
            posts += 1

    if faces:
        mesh = bpy.data.meshes.new(PROXY_PREFIX)
        mesh.from_pydata(verts, [], faces)
        mesh.uv_layers.new(name="UVMap")
        mesh.materials.append(invisible_material())
        obj = bpy.data.objects.new(PROXY_PREFIX, mesh)
        bpy.context.scene.collection.objects.link(obj)
    return {"wall_stations": walls, "trunk_posts": posts, "proxy_triangles": 2 * len(faces)}


def invisible_material() -> bpy.types.Material:
    """Fully transparent alpha-tested material (``mat_cutout_`` gets ksPerPixelAT at export).

    Belt and braces: in game the proxies were visible as dark posts and panels, so
    ``renderable`` off alone is not trusted (docs/kn5-format.md, open point 8).
    """
    existing = bpy.data.materials.get("mat_cutout_invisible")
    if existing is not None:
        return existing
    image = bpy.data.images.new("invisible.png", width=4, height=4, alpha=True)
    image.pixels.foreach_set([0.0] * 64)
    image.pack()
    mat = bpy.data.materials["mat_leaves"].copy()
    mat.name = "mat_cutout_invisible"
    node = next(n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE")
    node.image = image
    shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    mat.node_tree.links.new(node.outputs["Alpha"], shader.inputs["Alpha"])
    return mat


def _bisect(arc: list[float], s: float) -> int:
    lo, hi = 0, len(arc) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if arc[mid] < s:
            lo = mid + 1
        else:
            hi = mid
    return lo - 1


def hide_proxies(document: Any) -> int:
    """Mark proxy mesh nodes as physics-only (not rendered, no shadows)."""
    from dataclasses import replace

    count = 0

    def walk(node: Any) -> None:
        nonlocal count
        for idx, child in enumerate(getattr(node, "children", [])):
            if getattr(child, "name", "").startswith(PROXY_PREFIX) and hasattr(child, "renderable"):
                node.children[idx] = replace(child, renderable=False, cast_shadows=False)
                count += 1
            else:
                walk(child)

    walk(document.root)
    return count
