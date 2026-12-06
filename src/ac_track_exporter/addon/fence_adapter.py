"""Fences seen on Street View (assets/mizzole-fences-streetview.json).

Four looks, all original procedural cutout textures (scripts/make_roadside_textures.py):
``mesh_green`` plastic-coated diamond mesh, ``panel_green`` welded panels, ``bars_iron``
vertical bar railing, and chestnut wood as ``wood_rail`` (two rails) or ``wood_wire``
(posts and wire). One double-sided card per 2.5 m span (4 triangles) following the
ground, the post drawn at the start of each span; an optional low concrete wall below.

Objects are named ``SCENERY_fence_*`` (collision_adapter gives the near ones an invisible
wall, vegetation keeps plants out of them) and ``SCENERY_fence_base_*`` for the walls.

The ten boundary modules for open meadow verges (``track.boundary_modules``,
assets/mizzole-boundaries.json) are drawn by the same code: more card textures, walls of
any material (``base_material``), stone bollards. Their soft parts (flowers, ivy, lavender,
wild hedge, chain) are ``SCENERY_boundary_soft_*``: no collision wall.
"""

from __future__ import annotations

import bisect
import json
import math
from collections.abc import Callable
from pathlib import Path
from typing import Any

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from ..core.model import Vec3
from ..geo.road_builder import _frames
from ..track import boundary_modules
from . import impostors as imp

PROPS = imp.ASSETS.parent / "props"
SPAN_M = 2.5
BASE_THICKNESS_M = 0.25
SINK_M = 0.06
# texture, height the texture covers (m), nominal fence height it is drawn for (m), v range,
# whether v may repeat for taller fences
FENCE_TYPES: dict[str, tuple[str, float, float, tuple[float, float], bool]] = {
    "mesh_green": ("fence_mesh_green.png", 1.5, 1.5, (0.0, 1.0), True),
    "panel_green": ("fence_panel_green.png", 1.5, 1.5, (0.0, 1.0), True),
    "bars_iron": ("fence_bars_iron.png", 1.2, 1.2, (0.0, 1.0), False),
    "wood_rail": ("fence_wood.png", 1.16, 1.1, (0.5, 1.0), False),
    "wood_wire": ("fence_wood.png", 1.30, 1.25, (0.0, 0.5), False),
    **boundary_modules.CARD_TYPES,
}
BOLLARD_M = 0.22


def layout_path() -> Path | None:
    return next((p / "assets" / "mizzole-fences-streetview.json" for p in Path(__file__).resolve().parents
                 if (p / "assets" / "mizzole-fences-streetview.json").is_file()), None)


def load_layout(path: Path, length_m: float) -> list[dict[str, Any]]:
    rows = json.loads(path.read_text(encoding="utf-8"))
    for row in rows:
        if row["type"] not in FENCE_TYPES or row["side"] not in ("left", "right"):
            raise ValueError(f"Invalid fence row {row}")
        if not 0 <= float(row["start_m"]) < float(row["end_m"]):
            raise ValueError(f"Invalid fence stations {row}")
        if float(row["start_m"]) >= length_m:
            raise ValueError(f"Fence row starts beyond the {length_m:.0f} m route: {row}")
    return list(rows)  # a row may end past the finish: place_fences stops at the end


def ground_bvh() -> BVHTree:
    verts: list[Vector] = []
    faces: list[tuple[int, ...]] = []
    for name in ("3GRASS_terrain", "1GRASS_verge_L", "2GRASS_verge_R", "1ROAD_main"):
        obj = bpy.data.objects.get(name)
        if obj is None:
            continue
        offset = len(verts)
        verts.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        faces.extend(tuple(offset + i for i in p.vertices) for p in obj.data.polygons)
    return BVHTree.FromPolygons(verts, faces)


def building_bvh() -> BVHTree | None:
    """Houses and event structures: fences and props leave a gap there."""
    verts: list[Vector] = []
    faces: list[tuple[int, ...]] = []
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or not obj.name.startswith(
                ("CONTEXT_buildings", "CONTEXT_facades", "SCENERY_START_", "SCENERY_FINISH_", "SCENERY_Mizzole_")):
            continue
        offset = len(verts)
        verts.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        faces.extend(tuple(offset + i for i in p.vertices) for p in obj.data.polygons)
    return BVHTree.FromPolygons(verts, faces) if faces else None


class Route:
    """Stations along the centreline: positions, tangents, left normals, widths."""

    def __init__(self, points: list[Vec3], widths: tuple[float, ...]) -> None:
        self.points = points
        self.widths = widths
        self.frames = _frames(points, False)
        self.arc = [0.0]
        for a, b in zip(points, points[1:], strict=False):
            self.arc.append(self.arc[-1] + math.dist(a[:2], b[:2]))

    @property
    def length(self) -> float:
        return self.arc[-1]

    def at(self, s: float) -> tuple[Vector, Vector, Vector, float]:
        """Centre point, unit tangent, unit left normal and width at station ``s``."""
        i = min(len(self.arc) - 2, max(0, bisect.bisect_right(self.arc, s) - 1))
        t = (s - self.arc[i]) / max(1e-6, self.arc[i + 1] - self.arc[i])
        t = min(1.0, max(0.0, t))
        a, b = Vector(self.points[i]), Vector(self.points[i + 1])
        (ta, na), (tb, nb) = self.frames[i], self.frames[i + 1]
        tangent = Vector((ta[0] + (tb[0] - ta[0]) * t, ta[1] + (tb[1] - ta[1]) * t, 0)).normalized()
        normal = Vector((na[0] + (nb[0] - na[0]) * t, na[1] + (nb[1] - na[1]) * t, 0)).normalized()
        width = self.widths[i] + (self.widths[i + 1] - self.widths[i]) * t
        return a.lerp(b, t), tangent, normal, width

    def offset(self, s: float, side: int, gap: float) -> Vector:
        """Point ``gap`` metres beyond the carriageway edge on ``side`` (+1 left, -1 right)."""
        c, _, n, w = self.at(s)
        return Vector((c.x + n.x * side * (w / 2 + gap), c.y + n.y * side * (w / 2 + gap), c.z))


def fence_material(kind: str) -> bpy.types.Material:
    file_name = FENCE_TYPES[kind][0]
    name = "mat_cutout_fence_" + Path(file_name).stem.removeprefix("fence_")
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials["mat_leaves"].copy()
    mat.name = name
    node = next(n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE")
    node.image = imp.load_image(file_name, PROPS)
    node.interpolation = "Linear"
    shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    mat.node_tree.links.new(node.outputs["Alpha"], shader.inputs["Alpha"])
    return mat


def place_fences(points: list[Vec3], widths: tuple[float, ...],
                 nearest: Callable[[float, float, float], tuple[float, float, int]]) -> dict[str, Any]:
    path = layout_path()
    if path is None or not (PROPS / "fence_mesh_green.png").is_file():
        return {}
    route = Route(points, widths)
    rows = load_layout(path, route.length)
    modules_path = boundary_modules.layout_path()
    module_rows = boundary_modules.load(modules_path, route.length) if modules_path else []
    rows = rows + module_rows
    ground = ground_bvh()
    houses = building_bvh()
    default_base = "mat_concrete" if bpy.data.materials.get("mat_concrete") else "mat_stone"
    cards: dict[tuple[str, bool], imp.Cards] = {}
    # (material, soft) -> vertices, faces, uvs of walls and bollards
    bases: dict[tuple[str, bool], tuple[list[tuple[float, float, float]], list[tuple[int, ...]],
                                        list[tuple[float, float]]]] = {}
    stats: dict[str, Any] = {"segments": 0, "spans": 0, "spans_skipped": 0, "base_quads": 0, "metres": 0.0,
                             "module_rows": len(module_rows)}

    def add_base(key: tuple[str, bool], quad: list[tuple[float, float, float]], along: float,
                 length: float, height: float) -> None:
        verts, faces, uvs = bases.setdefault(key, ([], [], []))
        first = len(verts)
        verts.extend(quad)
        faces.append((first, first + 1, first + 2, first + 3))
        # 2 m per texture repeat along the wall, true height upward
        uvs.extend([(along, 0.0), (along + length / 2, 0.0), (along + length / 2, height / 2),
                    (along, height / 2)])
        stats["base_quads"] += 1

    def ground_z(p: Vector) -> float | None:
        hit = ground.ray_cast(Vector((p.x, p.y, p.z + 300)), Vector((0, 0, -1)), 600)[0]
        return None if hit is None else float(hit.z)

    def clear(p: Vector, z: float, gap: float) -> bool:
        distance, _, j = nearest(p.x, p.y, 30)
        if distance < widths[j] / 2 + min(gap, 0.4) - 0.05:
            return False  # an inner hairpin offset landing on another stretch of road
        return houses is None or houses.find_nearest(Vector((p.x, p.y, z + 0.6)), 0.6)[0] is None

    for row in rows:
        kind = row["type"]
        soft = bool(row.get("soft", False))
        base_key = (str(row.get("base_material", default_base)), soft)
        solid = kind in boundary_modules.SOLID_KINDS
        _, tex_height, nominal, (v0, v1), repeat = FENCE_TYPES.get(kind, ("", 1.0, 1.0, (0.0, 1.0), False))
        side = 1 if row["side"] == "left" else -1
        gap = float(row["gap_m"])
        height = float(row.get("height_m", nominal))
        base = float(row.get("base_m", 0.0))
        lift = float(row.get("lift_m", 0.0))
        s0, s1 = float(row["start_m"]), min(float(row["end_m"]), route.length - 0.5)
        if repeat:
            quad_height, v_top = height, v0 + (v1 - v0) * height / tex_height
        else:
            quad_height, v_top = height * tex_height / nominal, v1
        n_spans = max(1, round((s1 - s0) / SPAN_M))
        stations = [s0 + (s1 - s0) * k / n_spans for k in range(n_spans + 1)]
        posts: list[tuple[Vector, float] | None] = []
        for s in stations:
            p = route.offset(s, side, gap)
            z = ground_z(p)
            posts.append(None if z is None or not clear(p, z, gap) else (p, z))
        batch = cards.setdefault((kind, soft), imp.Cards()) if not solid else imp.Cards()
        placed = 0
        if kind == "bollards":  # a stone bollard at every post that has ground under it
            for k, post in enumerate(posts):
                if post is None:
                    continue
                p, z = post
                for quad in _bollard(p, z - SINK_M, height + SINK_M, route.at(stations[k])[1]):
                    add_base(base_key, quad, 0.0, BOLLARD_M, height)
                placed += 1
            stats["spans"] += placed
            stats["segments"] += 1 if placed else 0
            continue
        for k, (a, b) in enumerate(zip(posts, posts[1:], strict=False)):
            if a is None or b is None:
                stats["spans_skipped"] += 1
                continue
            (pa, za), (pb, zb) = a, b
            za, zb = za + lift + base - SINK_M, zb + lift + base - SINK_M
            if not solid:
                batch.ribbon(pa, pb, za, zb, quad_height + SINK_M, quad_height + SINK_M, (0.0, v0, 1.0, v_top))
            placed += 1
            stats["metres"] += (pa - pb).length
            if base > 0:
                quads = _base_wall(pa, pb, za - base, zb - base, base + SINK_M, side, route, stations[k],
                                   stations[k + 1], gap)
                for quad in quads:
                    add_base(base_key, quad, stations[k] / 2.0, SPAN_M, base + SINK_M)
            last_open = k + 1 == len(posts) - 1 or posts[k + 2] is None
            if last_open and not solid and kind not in boundary_modules.CARD_TYPES:
                # closing post: a narrow strip of the post texels
                d = (pb - pa).normalized() * 0.06
                batch.ribbon(pb, pb + d, zb, zb, quad_height + SINK_M, quad_height + SINK_M,
                             (0.0, v0, 0.024, v_top))
        stats["spans"] += placed
        stats["segments"] += 1 if placed else 0

    triangles = 0
    for (kind, soft), batch in cards.items():
        prefix = "SCENERY_boundary_soft_" if soft else "SCENERY_fence_"
        triangles += batch.link(f"{prefix}{kind}", fence_material(kind))
    for (material, soft), (verts, faces, uvs) in bases.items():
        if material == default_base and not soft:
            name = "SCENERY_fence_base"  # the original concrete bases keep their name
        else:
            name = f"{'SCENERY_boundary_soft_base_' if soft else 'SCENERY_fence_base_'}{material.removeprefix('mat_')}"
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts, [], faces)
        layer = mesh.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", [c for uv in uvs for c in uv])
        mesh.materials.append(bpy.data.materials.get(material) or bpy.data.materials["mat_stone"])
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        triangles += 2 * len(faces)
    stats["triangles"] = triangles
    stats["metres"] = round(stats["metres"], 1)
    return stats


def _base_wall(pa: Vector, pb: Vector, za: float, zb: float, height: float, side: int, route: Route,
               sa: float, sb: float, gap: float) -> list[list[tuple[float, float, float]]]:
    """Road face, top and back face of a low wall centred on the fence line (single-sided)."""
    half = BASE_THICKNESS_M / 2
    ia = route.offset(sa, side, gap - half)
    ib = route.offset(sb, side, gap - half)
    oa = route.offset(sa, side, gap + half)
    ob = route.offset(sb, side, gap + half)
    ta, tb = za + height, zb + height
    # Vertex order: bottom-start, bottom-end, top-end, top-start, seen from outside the wall.
    road = [(ia.x, ia.y, za), (ib.x, ib.y, zb), (ib.x, ib.y, tb), (ia.x, ia.y, ta)]
    top = [(ia.x, ia.y, ta), (ib.x, ib.y, tb), (ob.x, ob.y, tb), (oa.x, oa.y, ta)]
    back = [(ob.x, ob.y, zb), (oa.x, oa.y, za), (oa.x, oa.y, ta), (ob.x, ob.y, tb)]
    quads = [road, top, back]
    # make each face point away from the wall's centre line
    mid = (pa + pb) / 2
    centre = Vector((mid.x, mid.y, (za + zb) / 2 + height / 2))
    out = []
    for quad in quads:
        v = [Vector(c) for c in quad]
        normal = (v[1] - v[0]).cross(v[3] - v[0])
        face_centre = sum(v, Vector()) / 4
        if normal.dot(face_centre - centre) < 0:
            quad = [quad[1], quad[0], quad[3], quad[2]]
        out.append(quad)
    return out


def _bollard(p: Vector, z: float, height: float, tangent: Vector) -> list[list[tuple[float, float, float]]]:
    """Four sides and the top of a square stone bollard standing at ``p``."""
    h = BOLLARD_M / 2
    tx, ty = tangent.x * h, tangent.y * h
    nx, ny = -tangent.y * h, tangent.x * h
    corners = [(p.x - tx - nx, p.y - ty - ny), (p.x + tx - nx, p.y + ty - ny),
               (p.x + tx + nx, p.y + ty + ny), (p.x - tx + nx, p.y - ty + ny)]
    top = z + height
    quads = []
    for (ax, ay), (bx, by) in zip(corners, corners[1:] + corners[:1], strict=True):
        quads.append([(ax, ay, z), (bx, by, z), (bx, by, top), (ax, ay, top)])
    quads.append([(x, y, top) for x, y in corners])
    centre = Vector((p.x, p.y, z + height / 2))
    out = []
    for quad in quads:  # every face points away from the bollard's centre
        v = [Vector(c) for c in quad]
        normal = (v[1] - v[0]).cross(v[3] - v[0])
        if normal.dot(sum(v, Vector()) / 4 - centre) < 0:
            quad = quad[::-1]
        out.append(quad)
    return out
