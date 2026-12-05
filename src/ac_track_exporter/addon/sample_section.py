"""Refined, lightweight sample section: the first ~500 m after the start.

Layout follows the Street View notes in docs/references/sample-section-0-500.md.
Everything here is decorative SCENERY outside the carriageway, so it is built from
alpha-tested cards and thin ribbons with few triangles and small original textures.
The blob crowns and spherical bushes previously planted in the section are removed.
Positions of walls, bridge parapets and poles are indicative, not surveyed.
"""

from __future__ import annotations

import bisect
import math
import random
from array import array
from collections.abc import Callable
from typing import Any

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from ..core.model import Vec3
from ..geo.road_builder import _frames
from ..track import sample_textures as tex
from . import impostors as imp

SECTION_M = (40.0, 520.0)
VERGE_M = 0.6
# Zones in metres of planimetric arc; LEFT/RIGHT are relative to the driving direction.
VILLAGE = (40.0, 112.0)
BRIDGE = (118.0, 134.0)
LANE_END = 150.0
ORCHARD_END = 230.0

# Vegetation meshes from scenery_adapter replaced inside the section.
_REPLACED = ("SCENERY_trees", "SCENERY_trunks", "SCENERY_bushes")
# Objects that are not obstacles for placement (vegetation, markings, verges, ground).
_NOT_OBSTACLE = ("SCENERY_trees", "SCENERY_trunks", "SCENERY_bushes", "SCENERY_low_undergrowth",
                 "SCENERY_billboard", "SCENERY_valley_woodland", "SCENERY_road_markings",
                 "SCENERY_asphalt_repairs", "SCENERY_posts", "SCENERY_bands", "SCENERY_sample_")


class _Batch:
    """Quads with per-corner UVs, linked as one Blender object."""

    def __init__(self) -> None:
        self.verts: list[Vec3] = []
        self.faces: list[tuple[int, ...]] = []
        self.uvs: list[tuple[tuple[float, float], ...]] = []

    def quad(self, pts: list[Vector], uv: tuple[tuple[float, float], ...],
             outward: Vector | None = None, double: bool = False) -> None:
        if outward is not None:
            normal = (pts[1] - pts[0]).cross(pts[3] - pts[0])
            if normal.dot(outward) < 0:
                pts, uv = pts[::-1], uv[::-1]
        first = len(self.verts)
        self.verts.extend(tuple(p) for p in pts)
        self.faces.append((first, first + 1, first + 2, first + 3))
        self.uvs.append(uv)
        if double:
            self.faces.append((first + 3, first + 2, first + 1, first))
            self.uvs.append(uv[::-1])

    def link(self, name: str, material: bpy.types.Material) -> int:
        if not self.faces:
            return 0
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        layer = mesh.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", [c for face in self.uvs for corner in face for c in corner])
        mesh.materials.append(material)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return 2 * len(self.faces)


def _image(name: str, generated: tex.Image) -> bpy.types.Image:
    w, h, pixels = generated
    image = bpy.data.images.new(name, width=w, height=h, alpha=True)
    flat = array("f")
    for y in range(h - 1, -1, -1):  # Blender stores the bottom row first
        for r, g, b, a in pixels[y * w:(y + 1) * w]:
            flat.extend((r / 255, g / 255, b / 255, a / 255))
    image.pixels.foreach_set(flat)
    image.pack()
    return image


def _material(name: str, image: bpy.types.Image, cutout: bool) -> bpy.types.Material:
    mat = bpy.data.materials["mat_leaves"].copy()
    mat.name = name
    node = next(n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE")
    node.image = image
    node.interpolation = "Linear"
    if cutout:
        shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        mat.node_tree.links.new(node.outputs["Alpha"], shader.inputs["Alpha"])
    return mat


def _triangles(mesh: bpy.types.Mesh) -> int:
    return sum(len(p.vertices) - 2 for p in mesh.polygons)


def _remove_islands(name: str, inside: Callable[[float, float], bool]) -> tuple[int, int]:
    """Delete whole connected pieces (crowns, trunks, bushes) whose centre is inside.

    Returns the number of pieces and of triangles removed.
    """
    obj = bpy.data.objects.get(name)
    if obj is None:
        return 0, 0
    mesh = obj.data
    count = len(mesh.vertices)
    coords = array("f", [0.0]) * (3 * count)
    mesh.vertices.foreach_get("co", coords)
    parent = list(range(count))

    def find(a: int) -> int:
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for poly in mesh.polygons:
        vs = poly.vertices
        root = find(vs[0])
        for v in vs[1:]:
            other = find(v)
            if other != root:
                parent[other] = root
    sums: dict[int, list[float]] = {}
    for i in range(count):
        s = sums.setdefault(find(i), [0.0, 0.0, 0])
        s[0] += coords[3 * i]
        s[1] += coords[3 * i + 1]
        s[2] += 1
    dropped = {root for root, (x, y, n) in sums.items() if inside(x / n, y / n)}
    if not dropped:
        return 0, 0
    before = _triangles(mesh)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if find(v.index) in dropped], context="VERTS")
    bm.to_mesh(mesh)
    bm.free()
    return len(dropped), before - _triangles(mesh)


def refine_sample_section(
    points: list[Vec3],
    widths: tuple[float, ...],
    nearest: Callable[[float, float, float], tuple[float, float, int]],
) -> dict[str, Any]:
    rng = random.Random(20261204)
    frames = _frames(points, False)
    arc = [0.0]
    for a, b in zip(points, points[1:], strict=False):
        arc.append(arc[-1] + math.dist(a[:2], b[:2]))

    def index(s: float) -> int:
        return min(len(points) - 1, bisect.bisect_left(arc, s))

    first, last = index(SECTION_M[0]), index(SECTION_M[1])
    terrain = bpy.data.objects["3GRASS_terrain"].data
    ground_bvh = BVHTree.FromPolygons([v.co for v in terrain.vertices],
                                      [tuple(p.vertices) for p in terrain.polygons], all_triangles=True)

    def ground(x: float, y: float) -> float | None:
        hit = ground_bvh.ray_cast(Vector((x, y, 10000)), Vector((0, 0, -1)), 20000)[0]
        return None if hit is None else float(hit.z)

    # Obstacles near the section: buildings, OSM walls and vines, event furniture.
    xs = [p[0] for p in points[first:last + 1]]
    ys = [p[1] for p in points[first:last + 1]]
    box = (min(xs) - 90, min(ys) - 90, max(xs) + 90, max(ys) + 90)
    o_verts: list[Vector] = []
    o_faces: list[tuple[int, ...]] = []
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or not obj.name.startswith(("CONTEXT_", "SCENERY_")):
            continue
        if obj.name.startswith(_NOT_OBSTACLE):
            continue
        world = [obj.matrix_world @ v.co for v in obj.data.vertices]
        if not any(box[0] <= v.x <= box[2] and box[1] <= v.y <= box[3] for v in world):
            continue
        offset = len(o_verts)
        o_verts.extend(world)
        o_faces.extend(tuple(offset + i for i in p.vertices) for p in obj.data.polygons)
    obstacles = BVHTree.FromPolygons(o_verts, o_faces) if o_faces else None

    def blocked(x: float, y: float, z: float, radius: float) -> bool:
        if obstacles is None:
            return False
        if obstacles.find_nearest(Vector((x, y, z + 1.0)), radius)[0] is not None:
            return True
        return obstacles.ray_cast(Vector((x, y, z + 40)), Vector((0, 0, -1)), 41)[0] is not None

    def lateral(i: int, side: int, offset: float) -> tuple[Vector, Vector, Vector]:
        """Point at ``offset`` beyond the road edge, the outward axis and the tangent."""
        p, (t, n) = points[i], frames[i]
        out = Vector((n[0] * side, n[1] * side, 0))
        d = widths[i] / 2 + offset
        return Vector((p[0] + out.x * d, p[1] + out.y * d, 0)), out, Vector((t[0], t[1], 0))

    def clear_of_road(x: float, y: float, minimum: float) -> bool:
        distance, _, j = nearest(x, y, 40)
        return distance >= widths[j] / 2 + minimum

    stats: dict[str, Any] = {}

    def inside(x: float, y: float) -> bool:
        distance, _, j = nearest(x, y, 140)
        return first <= j <= last and distance < 130

    removed = [_remove_islands(name, inside) for name in _REPLACED]
    stats["removed_blob_pieces"] = sum(r[0] for r in removed)
    stats["triangles_removed"] = sum(r[1] for r in removed)

    # ------------------------------------------------------------------ materials
    def opaque(name: str, generated: tex.Image) -> bpy.types.Material:
        return _material(name, _image(name.removeprefix("mat_") + ".png", generated), False)

    def cutout(name: str, generated: tex.Image) -> bpy.types.Material:
        return _material(name, _image(name.removeprefix("mat_") + ".png", generated), True)

    mats = {
        "stone": opaque("mat_sample_drystone", tex.dry_stone_wall()),
        "plaster": opaque("mat_sample_plaster", tex.plaster()),
        "meadow": opaque("mat_sample_meadow", tex.meadow()),
    }
    use_impostors = imp.available()
    if use_impostors:  # CC0 Poly Haven plants baked to X-card impostors
        tree_mats = [imp.material(f"mat_cutout_tree_{k}", f"tree_broadleaf_{k}.png") for k in range(3)]
        bush_mat = imp.material("mat_cutout_bushes", "bushes_atlas.png")
    else:
        tree_mats = [cutout("mat_cutout_broadleaf", tex.broadleaf_tree())] * 3
        bush_mat = cutout("mat_cutout_woodland_edge", tex.woodland_edge())
    tree_cards = [imp.Cards() for _ in range(3)]
    bush_cards = imp.Cards()
    timber = bpy.data.materials["mat_bark"]
    steel = bpy.data.materials.get("mat_guardrail_steel") or bpy.data.materials["mat_post_black"]
    concrete = bpy.data.materials.get("mat_concrete") or mats["plaster"]
    wire = bpy.data.materials.get("mat_wire") or bpy.data.materials["mat_post_black"]
    pole_mat = bpy.data.materials.get("mat_pole") or timber
    vine = bpy.data.materials.get("mat_vine")
    batches = {key: _Batch() for key in ("stone", "plaster", "concrete", "steel", "timber", "wire",
                                         "poles", "woodland", "tree", "grass", "vines")}

    # ------------------------------------------------------------------ builders
    def ribbon_wall(kind: str, side: int, s0: float, s1: float, offset: float, height: float,
                    thickness: float, base: float = -0.3, u_scale: float = 2.0, v_scale: float = 1.0,
                    lift: float = 0.0) -> int:
        """Solid wall following the terrain; broken where blocked or too close to the road."""
        runs: list[list[tuple[Vector, Vector, Vector, float, float]]] = [[]]
        for i in range(max(index(s0), 1), min(index(s1), len(points) - 2) + 1):
            c, out, t = lateral(i, side, offset)
            z = ground(c.x, c.y)
            ok = (z is not None and clear_of_road(c.x, c.y, offset - 0.35)
                  and not blocked(c.x, c.y, z, thickness / 2 + 0.25))
            if ok:
                runs[-1].append((c, out, t, z + lift, arc[i]))
            elif runs[-1]:
                runs.append([])
        built = 0
        batch = batches[kind]
        for run in runs:
            if len(run) < 2:
                continue
            rows = []
            for c, out, _, z, _ in run:
                h0, h1 = z + base, z + height
                half = out * (thickness / 2)
                rows.append(((c - half).to_3d(), (c + half).to_3d(), h0, h1))
            for k in range(len(run) - 1):
                (ai, ao, a0, a1), (bi, bo, b0, b1) = rows[k], rows[k + 1]
                out = run[k][1]
                s_a, s_b = run[k][4] / u_scale, run[k + 1][4] / u_scale
                ib = [Vector((ai.x, ai.y, a0)), Vector((bi.x, bi.y, b0))]
                it = [Vector((ai.x, ai.y, a1)), Vector((bi.x, bi.y, b1))]
                ob = [Vector((ao.x, ao.y, a0)), Vector((bo.x, bo.y, b0))]
                ot = [Vector((ao.x, ao.y, a1)), Vector((bo.x, bo.y, b1))]
                batch.quad([ib[0], ib[1], it[1], it[0]],
                           ((s_a, a0 / v_scale), (s_b, b0 / v_scale), (s_b, b1 / v_scale), (s_a, a1 / v_scale)),
                           outward=-out)
                batch.quad([it[0], it[1], ot[1], ot[0]],
                           ((s_a, 0), (s_b, 0), (s_b, thickness / v_scale), (s_a, thickness / v_scale)),
                           outward=Vector((0, 0, 1)))
                batch.quad([ob[0], ob[1], ot[1], ot[0]],
                           ((s_a, a0 / v_scale), (s_b, b0 / v_scale), (s_b, b1 / v_scale), (s_a, a1 / v_scale)),
                           outward=out)
            for end, sign in ((0, -1), (-1, 1)):
                ri, ro, r0, r1 = rows[end]
                batch.quad([Vector((ri.x, ri.y, r0)), Vector((ro.x, ro.y, r0)),
                            Vector((ro.x, ro.y, r1)), Vector((ri.x, ri.y, r1))],
                           ((0, r0 / v_scale), (thickness / u_scale, r0 / v_scale),
                            (thickness / u_scale, r1 / v_scale), (0, r1 / v_scale)),
                           outward=run[end][2] * sign)
            built += len(run)
        return built

    def posts(kind: str, side: int, s0: float, s1: float, offset: float, spacing: float,
              height: float, size: float) -> int:
        count = 0
        s = s0
        while s <= s1:
            c, out, t = lateral(index(s), side, offset)
            z = ground(c.x, c.y)
            if z is not None and clear_of_road(c.x, c.y, offset - 0.35) and not blocked(c.x, c.y, z, 0.3):
                a, b = out * (size / 2), t * (size / 2)
                corners = [c - a - b, c + a - b, c + a + b, c - a + b]
                for k in range(4):
                    p, q = corners[k], corners[(k + 1) % 4]
                    batches[kind].quad([Vector((p.x, p.y, z - 0.2)), Vector((q.x, q.y, z - 0.2)),
                                        Vector((q.x, q.y, z + height)), Vector((p.x, p.y, z + height))],
                                       ((0, 0), (0.25, 0), (0.25, 1), (0, 1)),
                                       outward=((p + q) / 2 - c).to_3d())
                count += 1
            s += spacing
        return count

    def strands(side: int, s0: float, s1: float, offset: float, heights: tuple[float, ...]) -> None:
        for i in range(max(index(s0), 1), min(index(s1), len(points) - 2)):
            a, _, _ = lateral(i, side, offset)
            b, _, _ = lateral(i + 1, side, offset)
            za, zb = ground(a.x, a.y), ground(b.x, b.y)
            if za is None or zb is None or blocked(a.x, a.y, za, 0.3):
                continue
            for h in heights:
                batches["wire"].quad([Vector((a.x, a.y, za + h)), Vector((b.x, b.y, zb + h)),
                                      Vector((b.x, b.y, zb + h + 0.022)), Vector((a.x, a.y, za + h + 0.022))],
                                     ((0, 0), (1, 0), (1, 1), (0, 1)), double=True)

    def tree(x: float, y: float, height: float, spread: float) -> bool:
        z = ground(x, y)
        if z is None or blocked(x, y, z, spread * 0.3) or not clear_of_road(x, y, spread * 0.4 + 0.8):
            return False
        tree_cards[rng.randrange(3)].xplant(x, y, z, height, spread, imp.FULL, rng.uniform(0, math.pi), sink=0.3)
        return True

    def bush(x: float, y: float, size: float) -> bool:
        z = ground(x, y)
        if z is None or blocked(x, y, z, size * 0.3) or not clear_of_road(x, y, size * 0.45 + 0.5):
            return False
        bush_cards.xplant(x, y, z, size, size * 1.1, rng.choice(imp.BUSHES), rng.uniform(0, math.pi), sink=0.15)
        return True

    def woodland(side: int, s0: float, s1: float) -> tuple[int, int]:
        """Woodland edge: scrub in front, a dense row of broadleaves, taller trees behind."""
        shrubs = trees = 0
        s = s0
        while s < s1:
            c, _, _ = lateral(index(s), side, rng.uniform(1.4, 2.6))
            shrubs += bush(c.x, c.y, rng.uniform(1.8, 3.2))
            s += rng.uniform(1.8, 2.8)
        for depth, spacing, h0, h1 in ((5.5, 4.5, 7.0, 10.5), (10.0, 6.0, 10.0, 14.0), (16.0, 7.5, 12.5, 17.0)):
            s = s0 + rng.uniform(0, spacing)
            while s < s1:
                c, _, _ = lateral(index(s), side, depth + rng.uniform(-1.8, 1.8))
                h = rng.uniform(h0, h1)
                trees += tree(c.x, c.y, h, h * rng.uniform(0.8, 0.95))
                s += spacing * rng.uniform(0.75, 1.25)
        return shrubs, trees

    # ------------------------------------------------------------------ zones
    LEFT, RIGHT = 1, -1
    stats["village_stone_wall_stations"] = ribbon_wall("stone", RIGHT, *VILLAGE, 0.95, 1.9, 0.45)
    stats["village_plaster_wall_stations"] = ribbon_wall("plaster", LEFT, *VILLAGE, 0.9, 1.0, 0.3,
                                                         u_scale=1.0, v_scale=1.0)
    stats["lane_stone_wall_stations"] = (ribbon_wall("stone", RIGHT, VILLAGE[1], BRIDGE[0], 0.95, 1.3, 0.45)
                                         + ribbon_wall("stone", RIGHT, BRIDGE[1], LANE_END, 0.95, 1.3, 0.45))
    for side in (LEFT, RIGHT):  # bridge parapets with a steel handrail on top
        ribbon_wall("concrete", side, *BRIDGE, 0.75, 0.55, 0.3, u_scale=1.5, v_scale=1.5)
        ribbon_wall("steel", side, *BRIDGE, 0.75, 0.05, 0.05, base=0.0, lift=1.0)
        posts("steel", side, BRIDGE[0], BRIDGE[1], 0.75, 1.6, 1.05, 0.05)
    stats["fence_posts"] = posts("timber", LEFT, VILLAGE[1] + 2, LANE_END, 1.6, 2.5, 1.15, 0.09)
    strands(LEFT, VILLAGE[1] + 2, LANE_END, 1.6, (0.45, 0.9))
    riparian = 0
    for s, side, offset, height in ((104, LEFT, 7, 15), (112, RIGHT, 6, 13), (127, LEFT, 9, 16),
                                    (124, RIGHT, 8, 14), (140, RIGHT, 6, 12), (146, LEFT, 12, 13),
                                    (92, RIGHT, 9, 12), (60, LEFT, 14, 11)):
        c, _, _ = lateral(index(s), side, offset)
        riparian += tree(c.x, c.y, height, height * 0.8)
    stats["riparian_trees"] = riparian

    # SP35: continuous woodland edge on the left, scrub in front of taller trees.
    stats["woodland_shrubs"], stats["woodland_trees"] = woodland(LEFT, LANE_END, SECTION_M[1])

    # Right of the SP35: low orchard trees, then vineyard rows square to the road.
    orchard = 0
    for s in range(int(LANE_END) + 6, int(ORCHARD_END), 7):
        for depth in (6.0, 12.0, 18.0):
            c, _, _ = lateral(index(s), RIGHT, depth + rng.uniform(-0.8, 0.8))
            orchard += tree(c.x, c.y, rng.uniform(3.4, 4.4), rng.uniform(3.6, 4.6))
    stats["orchard_trees"] = orchard
    rows = 0
    if vine is not None:
        s = ORCHARD_END
        while s < SECTION_M[1]:
            i = index(s)
            start, out, _ = lateral(i, RIGHT, 4.0)
            for k in range(10):  # 6 m segments, up to 60 m deep
                a, b = start + out * (6 * k), start + out * (6 * k + 6)
                za, zb = ground(a.x, a.y), ground(b.x, b.y)
                if (za is None or zb is None or blocked(a.x, a.y, za, 1.0) or blocked(b.x, b.y, zb, 1.0)
                        or not clear_of_road(b.x, b.y, 3.0)):
                    break
                batches["vines"].quad([Vector((a.x, a.y, za - 0.05)), Vector((b.x, b.y, zb - 0.05)),
                                       Vector((b.x, b.y, zb + 1.7)), Vector((a.x, a.y, za + 1.7))],
                                      ((0, 0), (1, 0), (1, 1), (0, 1)), double=True)
                if k == 0:
                    rows += 1
            s += 2.8
    stats["vine_rows"] = rows

    # Wooden utility poles with three slack cables along the right verge.
    tops: list[Vector] = []
    for s in range(int(LANE_END) + 15, int(SECTION_M[1]), 42):
        c, out, t = lateral(index(s), RIGHT, 2.8)
        z = ground(c.x, c.y)
        if z is None or blocked(c.x, c.y, z, 0.5):
            continue
        for k in range(4):
            a = c + (out if k % 2 == 0 else t) * (0.11 if k < 2 else -0.11)
            b = c + (t if k % 2 == 0 else -out) * (0.11 if k < 2 else -0.11)
            batches["poles"].quad([Vector((a.x, a.y, z - 0.3)), Vector((b.x, b.y, z - 0.3)),
                                   Vector((b.x, b.y, z + 8.2)), Vector((a.x, a.y, z + 8.2))],
                                  ((0, 0), (0.3, 0), (0.3, 4), (0, 4)), double=True)
        tops.append(Vector((c.x, c.y, z + 8.0)))
    for a, b in zip(tops, tops[1:], strict=False):
        across = Vector((-(b - a).y, (b - a).x, 0)).normalized()
        for lateral_m in (-0.45, 0.0, 0.45):
            cable = [a.lerp(b, f) + across * lateral_m - Vector((0, 0, 1.4 * 4 * f * (1 - f)))
                     for f in (0, 0.2, 0.4, 0.6, 0.8, 1)]
            for p, q in zip(cable, cable[1:], strict=False):
                batches["wire"].quad([p, q, q + Vector((0, 0, 0.03)), p + Vector((0, 0, 0.03))],
                                     ((0, 0), (1, 0), (1, 1), (0, 1)), double=True)
    stats["utility_poles"] = len(tops)

    # Verge grass and weeds: whole-track pass in vegetation_adapter (skips walls and parapets).

    # Green meadow on the ground and verges next to the road (visual only).
    meadow = mats["meadow"]
    recoloured = 0
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or not obj.name.startswith(("3GRASS_", "1GRASS_", "2GRASS_")):
            continue
        mesh = obj.data
        slot = len(mesh.materials)
        mesh.materials.append(meadow)
        for poly in mesh.polygons:
            x, y, _ = poly.center
            distance, _, j = nearest(x, y, 75)
            if first <= j <= last and distance < 60:
                poly.material_index = slot
                recoloured += 1
    stats["meadow_faces"] = recoloured

    # ------------------------------------------------------------------ objects
    names = {"stone": mats["stone"], "plaster": mats["plaster"], "concrete": concrete, "steel": steel,
             "timber": timber, "wire": wire, "poles": pole_mat}
    if vine is not None:
        names["vines"] = vine
    triangles = 0
    for key, material in names.items():
        triangles += batches[key].link(f"SCENERY_sample_{key}", material)
    for k, cards in enumerate(tree_cards):
        triangles += cards.link(f"SCENERY_sample_tree_{k}", tree_mats[k])
    triangles += bush_cards.link("SCENERY_sample_bushes", bush_mat)
    stats["triangles_added"] = triangles
    return stats
