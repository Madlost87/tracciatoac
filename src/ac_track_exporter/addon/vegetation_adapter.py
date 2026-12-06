"""Whole-track vegetation pass with CC0 impostors (X cards), replacing blob geometry.

* every faceted crown + trunk becomes one crossed-card tree of the same height;
* every spherical bush becomes a crossed-card shrub;
* the procedural cutout trees (roadside billboards, valley woodland) use the impostors;
* a continuous tall-grass ribbon and scattered wild weeds line both verges,
  interrupted by walls, buildings, guardrails and event furniture;
* the ground and verges get the baked meadow tile (4 m repeat).

All of this is decorative SCENERY: none of it is a physics mesh.
"""

from __future__ import annotations

import math
import random
from array import array
from collections.abc import Callable
from typing import Any

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from ..core.model import Vec3
from ..geo.road_builder import _frames
from . import impostors as imp

# Solid objects that interrupt verge grass (and that the grass must not poke through).
SOLID_PREFIXES = ("CONTEXT_", "SCENERY_surveyed_guardrail", "SCENERY_drystone_wall", "SCENERY_sample_stone",
                  "SCENERY_sample_plaster", "SCENERY_sample_concrete", "SCENERY_START_", "SCENERY_FINISH_",
                  "SCENERY_Mizzole_", "SCENERY_fence_", "SCENERY_props_", "SCENERY_pole_lamps", "SCENERY_boundary_")
NOT_SOLID = ("CONTEXT_vines",)

# Street View survey 2026-12-04 (docs/references/street-view-full-route.md), metres of arc.
# Olive groves along the SP35 terraces and the start of Via Bisano.
OLIVES = ((1150.0, 1950.0), (2700.0, 3450.0))
# Olive groves planted in rows: (start, end, side), side 0 = both. Street View: terraces
# with olives on the SP35 (1.2-1.9 km), Via Bisano (2.7-3.4 km), olives on the valley
# side at ~5.6 km and below Via della Torre (6.4-6.9 km).
GROVES = ((1150.0, 1950.0, 0), (2700.0, 3450.0, 0), (5560.0, 5700.0, -1), (6400.0, 6900.0, -1))
GROVE_ROW_M, GROVE_STEP_M = 6.5, 5.5  # traditional Veneto spacing, roughly 6 x 6 m
GROVE_DEPTH_M = (5.5, 34.0)  # from the carriageway edge
# Woodland belts: (start, end, side) with side +1 = left, -1 = right of the driving direction.
WOODLAND = ((1950.0, 2250.0, 1), (2350.0, 2650.0, 1), (2350.0, 2650.0, -1),
            (3950.0, 4300.0, 1), (3950.0, 4300.0, -1), (5550.0, 6950.0, 1))
# Copses: small groups of broadleaves on field edges, all along the route, in the band between
# the verge belts and the distant woods (which start ~70 m from the road). Own RNG, so adding
# them does not move any other plant.
COPSE_SPACING_M = (80.0, 150.0)  # along the road, per side
COPSE_DEPTH_M = (24.0, 115.0)  # carriageway edge to the near edge of the group
COPSE_RADIUS_M = (7.0, 16.0)
# Hedgerows on bare ground: probe 7-25 m out every 4 m, at least 40 m of bare ground.
HEDGE_PROBES_M = (7.0, 12.0, 18.0, 25.0)
HEDGE_STEP_M = 4.0
HEDGE_MIN_RUN_M = 40.0
HEDGE_DEPTH_M = (9.0, 18.0)


def olive_materials() -> list[bpy.types.Material]:
    """Baked CC0 olive impostors (olive_0..2.png); else a grey-green broadleaf."""
    files = [f"olive_{k}.png" for k in range(3) if (imp.ASSETS / f"olive_{k}.png").is_file()]
    if files:
        return [imp.material(f"mat_cutout_tree_olive_{k}", f) for k, f in enumerate(files)]
    return [olive_material()]


def olive_material() -> bpy.types.Material:
    """Grey-green, slightly translucent-looking variant of an impostor tree."""
    name = "mat_cutout_tree_olive"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    src = imp.load_image("tree_broadleaf_1.png")
    w, h = src.size
    px = array("f", [0.0]) * (w * h * 4)
    src.pixels.foreach_get(px)
    for i in range(0, len(px), 4):
        r, g, b = px[i], px[i + 1], px[i + 2]
        grey = (r + g + b) / 3
        px[i], px[i + 1], px[i + 2] = (0.55 * r + 0.45 * grey) * 1.05, (0.55 * g + 0.45 * grey) * 1.02, \
            (0.55 * b + 0.45 * grey) * 1.08
    image = bpy.data.images.new("tree_olive.png", width=w, height=h, alpha=True)
    image.pixels.foreach_set(px)
    image.pack()
    mat = imp.material(name, "tree_broadleaf_1.png")
    next(n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE").image = image
    return mat


def islands(obj: bpy.types.Object) -> list[tuple[Vector, Vector]]:
    """Bounding boxes (min, max) of the connected pieces of a mesh object."""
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
    boxes: dict[int, list[float]] = {}
    for i in range(count):
        x, y, z = coords[3 * i], coords[3 * i + 1], coords[3 * i + 2]
        b = boxes.setdefault(find(i), [x, y, z, x, y, z])
        b[0], b[1], b[2] = min(b[0], x), min(b[1], y), min(b[2], z)
        b[3], b[4], b[5] = max(b[3], x), max(b[4], y), max(b[5], z)
    m = obj.matrix_world
    return [(m @ Vector(b[:3]), m @ Vector(b[3:])) for b in boxes.values()]


def solid_bvh() -> BVHTree | None:
    verts: list[Vector] = []
    faces: list[tuple[int, ...]] = []
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or not obj.name.startswith(SOLID_PREFIXES) or obj.name.startswith(NOT_SOLID):
            continue
        offset = len(verts)
        m = obj.matrix_world
        verts.extend(m @ v.co for v in obj.data.vertices)
        faces.extend(tuple(offset + i for i in p.vertices) for p in obj.data.polygons)
    return BVHTree.FromPolygons(verts, faces) if faces else None


def remove_object(name: str) -> None:
    obj = bpy.data.objects.get(name)
    if obj is not None:
        mesh = obj.data
        bpy.data.objects.remove(obj)
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)


def impostor_vegetation(
    points: list[Vec3],
    widths: tuple[float, ...],
    nearest: Callable[[float, float, float], tuple[float, float, int]],
) -> dict[str, Any]:
    if not imp.available():
        return {"skipped": "assets/vegetation missing"}
    rng = random.Random(20261205)
    stats: dict[str, Any] = {}
    terrain = bpy.data.objects["3GRASS_terrain"].data
    ground_bvh = BVHTree.FromPolygons([v.co for v in terrain.vertices],
                                      [tuple(p.vertices) for p in terrain.polygons], all_triangles=True)

    def ground(x: float, y: float) -> float | None:
        hit = ground_bvh.ray_cast(Vector((x, y, 10000)), Vector((0, 0, -1)), 20000)[0]
        return None if hit is None else float(hit.z)

    solids = solid_bvh()

    def blocked(x: float, y: float, z: float, radius: float) -> bool:
        if solids is None:
            return False
        if solids.find_nearest(Vector((x, y, z + 0.8)), radius)[0] is not None:
            return True
        return solids.ray_cast(Vector((x, y, z + 40)), Vector((0, 0, -1)), 40.5)[0] is not None

    def clear_of_road(x: float, y: float, minimum: float) -> bool:
        distance, _, j = nearest(x, y, 40)
        return distance >= widths[j] / 2 + minimum

    tree_mats = [imp.material(f"mat_cutout_tree_{k}", f"tree_broadleaf_{k}.png") for k in range(3)]
    olive_mats = olive_materials()
    trees = [imp.Cards() for _ in range(3)]
    olive_cards = [imp.Cards() for _ in olive_mats]

    # olive_1 is a leaning, wind-shaped tree: use it sparingly
    olive_pick = (0, 0, 0, 2, 2, 2, 1) if len(olive_cards) > 2 else tuple(range(len(olive_cards)))
    olive_cells: set[tuple[int, int]] = set()

    def plant_olive(x: float, y: float, z: float, size: float) -> None:
        k = rng.choice(olive_pick)
        olive_cards[k].xplant(x, y, z, size, size, imp.FULL, rng.uniform(0, math.pi), sink=0.12)
        olive_cells.add((math.floor(x / 8), math.floor(y / 8)))

    bushes = imp.Cards()
    grass = imp.Cards()
    arc = [0.0]
    for a, b in zip(points, points[1:], strict=False):
        arc.append(arc[-1] + math.dist(a[:2], b[:2]))

    def station(x: float, y: float) -> float:
        distance, _, j = nearest(x, y, 120)
        return arc[j] if distance != math.inf else -1.0

    def olive_zone(s: float) -> bool:
        return any(a <= s < b for a, b in OLIVES)

    # ---- blob trees -> impostor trees (trunk pieces give position and height)
    replaced = olives = 0
    trunks = bpy.data.objects.get("SCENERY_trunks")
    if trunks is not None:
        for lo, hi in islands(trunks):
            x, y = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
            height = (hi.z - lo.z) / 0.65 * rng.uniform(1.0, 1.12)
            if height < 2.0:
                continue
            if olive_zone(station(x, y)) and rng.random() < 0.8:
                plant_olive(x, y, lo.z, rng.uniform(4.2, 5.8))  # low, wide, silver grey-green
                olives += 1
                continue
            k = rng.randrange(3)
            trees[k].xplant(x, y, lo.z, height, height * rng.uniform(0.85, 1.0), imp.FULL, rng.uniform(0, math.pi))
            replaced += 1
    stats["olive_trees"] = olives
    for name in ("SCENERY_trees", "SCENERY_trunks"):
        remove_object(name)
    for name in [o.name for o in bpy.context.scene.objects if o.name.startswith("SCENERY_trees_Mizzole_shade_")]:
        lo, hi = islands(bpy.data.objects[name])[0]
        z = ground((lo.x + hi.x) / 2, (lo.y + hi.y) / 2)
        if z is not None:
            h = hi.z - z
            trees[0].xplant((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, z, h, h * 1.05, imp.FULL, rng.uniform(0, math.pi))
            replaced += 1
        remove_object(name)
    remove_object("SCENERY_Mizzole_shade_trunk")
    stats["trees_replaced"] = replaced

    # ---- blob bushes -> impostor shrubs
    shrubs = 0
    blob_bushes = bpy.data.objects.get("SCENERY_bushes")
    if blob_bushes is not None:
        for lo, hi in islands(blob_bushes):
            x, y = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
            radius = max(hi.x - lo.x, hi.y - lo.y) / 2
            z = ground(x, y)
            if z is None:
                continue
            size = radius * rng.uniform(2.0, 2.6)
            bushes.xplant(x, y, z, size, size, rng.choice(imp.BUSHES), rng.uniform(0, math.pi), sink=0.1)
            shrubs += 1
        remove_object("SCENERY_bushes")
    stats["bushes_replaced"] = shrubs

    # ---- woodland belts seen in Street View: scrub in front, broadleaves behind
    frames = _frames(points, False)

    def lateral(i: int, side: int, offset: float) -> Vector:
        p, (_, n) = points[i], frames[i]
        d = widths[i] / 2 + offset
        return Vector((p[0] + n[0] * side * d, p[1] + n[1] * side * d, 0))

    def index_at(s: float) -> int:
        lo, hi = 0, len(arc) - 1
        while lo < hi:
            mid = (lo + hi) // 2
            if arc[mid] < s:
                lo = mid + 1
            else:
                hi = mid
        return min(lo, len(points) - 1)

    belt_trees = belt_shrubs = 0
    for s0, s1, side in WOODLAND:
        s = s0
        while s < s1:
            c = lateral(index_at(s), side, rng.uniform(1.6, 3.0))
            z = ground(c.x, c.y)
            size = rng.uniform(1.8, 3.2)
            if z is not None and clear_of_road(c.x, c.y, size * 0.45 + 0.6) and not blocked(c.x, c.y, z, 0.8):
                bushes.xplant(c.x, c.y, z, size, size * 1.1, rng.choice(imp.BUSHES), rng.uniform(0, math.pi))
                belt_shrubs += 1
            s += rng.uniform(2.2, 3.4)
        for depth, spacing, h0, h1 in ((6.0, 5.0, 8.0, 12.0), (11.0, 6.5, 11.0, 15.0), (17.0, 8.0, 13.0, 18.0)):
            s = s0 + rng.uniform(0, spacing)
            while s < s1:
                c = lateral(index_at(s), side, depth + rng.uniform(-2.0, 2.0))
                z = ground(c.x, c.y)
                h = rng.uniform(h0, h1)
                if z is not None and clear_of_road(c.x, c.y, h * 0.4 + 0.8) and not blocked(c.x, c.y, z, 1.5):
                    trees[rng.randrange(3)].xplant(c.x, c.y, z, h, h * rng.uniform(0.8, 0.95), imp.FULL,
                                                   rng.uniform(0, math.pi), sink=0.3)
                    belt_trees += 1
                s += spacing * rng.uniform(0.75, 1.25)
    stats["woodland_belt_trees"] = belt_trees
    stats["woodland_belt_shrubs"] = belt_shrubs

    # ---- olive groves in straight rows, parcel by parcel (~120 m of road each)
    vine_cells: set[tuple[int, int]] = set()
    vines = bpy.data.objects.get("CONTEXT_vines")
    if vines is not None:
        m = vines.matrix_world
        for v in vines.data.vertices:
            w = m @ v.co
            vine_cells.add((math.floor(w.x / 8), math.floor(w.y / 8)))
    grove_trees = 0
    for g0, g1, only in GROVES:
        p0 = g0
        while p0 < g1:
            p1 = min(g1, p0 + rng.uniform(95, 140))
            mid = index_at((p0 + p1) / 2)
            (tx, ty), _ = frames[mid]
            ox, oy = points[mid][0], points[mid][1]
            for side in ((1, -1) if only == 0 else (only,)):
                if rng.random() > 0.78:
                    continue  # not every parcel is an olive grove
                far = rng.uniform(16.0, GROVE_DEPTH_M[1])
                half = (p1 - p0) / 2 + 30
                a = -half + rng.uniform(0, GROVE_STEP_M)
                while a < half:
                    b = widths[mid] / 2 + GROVE_DEPTH_M[0]
                    while b < widths[mid] / 2 + far + 25:
                        x = ox + tx * a - ty * side * b + rng.uniform(-0.4, 0.4)
                        y = oy + ty * a + tx * side * b + rng.uniform(-0.4, 0.4)
                        b += GROVE_ROW_M
                        d, _, j = nearest(x, y, 80)
                        if d == math.inf or not p0 <= arc[j] < p1:
                            continue
                        (jx, jy), _ = frames[j]
                        if (jx * (y - points[j][1]) - jy * (x - points[j][0])) * side <= 0:
                            continue
                        if not widths[j] / 2 + GROVE_DEPTH_M[0] <= d <= widths[j] / 2 + far:
                            continue
                        if (math.floor(x / 8), math.floor(y / 8)) in vine_cells or rng.random() < 0.05:
                            continue
                        z = ground(x, y)
                        if z is None or blocked(x, y, z, 2.2):
                            continue
                        plant_olive(x, y, z, rng.uniform(4.2, 5.8))
                        grove_trees += 1
                    a += GROVE_STEP_M
            p0 = p1
    stats["olive_grove_trees"] = grove_trees

    # ---- copses: groups of broadleaves between the fields, with scrub around the edge
    crng = random.Random(20261206)

    def free(x: float, y: float, min_edge: float, radius: float) -> float | None:
        """Ground height if a plant fits here, else None."""
        cell = (math.floor(x / 8), math.floor(y / 8))
        if cell in vine_cells or cell in olive_cells:
            return None
        d, _, j = nearest(x, y, 60)
        if d < widths[j] / 2 + min_edge:
            return None
        z = ground(x, y)
        return None if z is None or blocked(x, y, z, radius) else z

    copses = copse_trees = copse_shrubs = 0
    s = crng.uniform(*COPSE_SPACING_M) / 2
    while s < arc[-1] - 30:
        i = index_at(s)
        (tx, ty), _ = frames[i]
        for side in (1, -1):
            if crng.random() < 0.2:
                continue
            radius = crng.uniform(*COPSE_RADIUS_M)
            centre = lateral(i, side, crng.uniform(*COPSE_DEPTH_M) + radius)
            shift = crng.uniform(-25.0, 25.0)
            cx, cy = centre.x + tx * shift, centre.y + ty * shift
            planted = 0
            for _ in range(round(radius * crng.uniform(0.55, 0.8))):
                angle, r = crng.uniform(0, math.tau), math.sqrt(crng.random()) * radius
                x, y = cx + math.cos(angle) * r, cy + math.sin(angle) * r
                z = free(x, y, COPSE_DEPTH_M[0] - 4.0, 2.5)
                if z is None:
                    continue
                h = crng.uniform(9.0, 15.0) * (1.1 - 0.25 * r / radius)  # tallest in the middle
                trees[crng.randrange(3)].xplant(x, y, z, h, h * crng.uniform(0.8, 0.95), imp.FULL,
                                                crng.uniform(0, math.pi), sink=0.3)
                planted += 1
            if not planted:
                continue
            copses += 1
            copse_trees += planted
            for _ in range(crng.randint(2, 5)):
                angle, r = crng.uniform(0, math.tau), radius * crng.uniform(0.85, 1.2)
                x, y = cx + math.cos(angle) * r, cy + math.sin(angle) * r
                z = free(x, y, COPSE_DEPTH_M[0] - 6.0, 0.8)
                if z is None:
                    continue
                size = crng.uniform(1.8, 3.0)
                bushes.xplant(x, y, z, size, size * 1.1, crng.choice(imp.BUSHES), crng.uniform(0, math.pi))
                copse_shrubs += 1
        s += crng.uniform(*COPSE_SPACING_M)
    stats["copses"] = copses
    stats["copse_trees"] = copse_trees
    stats["copse_shrubs"] = copse_shrubs

    # ---- field-edge hedgerows where the ground beside the road is still bare: Street View
    # shows hedges, shrubs and lone trees between the parcels, never wide empty lawns.
    hrng = random.Random(20261207)
    occupied: set[tuple[int, int]] = set()
    for cards in (*trees, *olive_cards, bushes):
        vs = cards.verts
        for k in range(0, len(vs) - 1, 4):  # each quad starts with its two ground corners
            occupied.add((math.floor((vs[k][0] + vs[k + 1][0]) / 16), math.floor((vs[k][1] + vs[k + 1][1]) / 16)))

    def bare(x: float, y: float) -> bool:
        cell = (math.floor(x / 8), math.floor(y / 8))
        if cell in vine_cells or cell in olive_cells or cell in occupied:
            return False
        z = ground(x, y)
        return z is not None and clear_of_road(x, y, 4.0) and not blocked(x, y, z, 3.0)

    hedge_runs = hedge_shrubs = hedge_trees = loose_plants = 0
    hedge_metres = 0.0

    def hedgerow(s0: float, s1: float, side: int) -> None:
        nonlocal hedge_shrubs, hedge_trees, loose_plants
        depth, phase = hrng.uniform(*HEDGE_DEPTH_M), hrng.uniform(0, math.tau)
        s = s0 + hrng.uniform(0.0, 2.0)
        while s < s1:
            if hrng.random() < 0.1:  # a field gate or a missing shrub
                s += hrng.uniform(3.0, 6.0)
                continue
            c = lateral(index_at(s), side, depth + 1.5 * math.sin(s / 23 + phase) + hrng.uniform(-0.4, 0.4))
            z = free(c.x, c.y, 5.0, 1.0)
            if z is not None:
                if hrng.random() < 0.07:
                    h = hrng.uniform(7.0, 12.0)
                    trees[hrng.randrange(3)].xplant(c.x, c.y, z, h, h * hrng.uniform(0.8, 0.95), imp.FULL,
                                                    hrng.uniform(0, math.pi), sink=0.3)
                    hedge_trees += 1
                else:
                    size = hrng.uniform(1.6, 2.7)
                    bushes.xplant(c.x, c.y, z, size, size * 1.15, hrng.choice(imp.BUSHES), hrng.uniform(0, math.pi))
                    hedge_shrubs += 1
            s += hrng.uniform(1.5, 2.2)
        for _ in range(int((s1 - s0) / 35)):  # loose shrubs and the odd lone tree in front
            c = lateral(index_at(hrng.uniform(s0, s1)), side, hrng.uniform(5.0, max(5.5, depth - 3.0)))
            z = free(c.x, c.y, 4.5, 1.5)
            if z is None:
                continue
            if hrng.random() < 0.3:
                h = hrng.uniform(6.0, 11.0)
                trees[hrng.randrange(3)].xplant(c.x, c.y, z, h, h * hrng.uniform(0.8, 0.95), imp.FULL,
                                                hrng.uniform(0, math.pi), sink=0.3)
            else:
                size = hrng.uniform(1.4, 2.4)
                bushes.xplant(c.x, c.y, z, size, size * 1.1, hrng.choice(imp.BUSHES), hrng.uniform(0, math.pi))
            loose_plants += 1

    for side in (1, -1):
        start: float | None = None
        s = 60.0
        while s < arc[-1] - 20:
            i = index_at(s)
            probes = [lateral(i, side, d) for d in HEDGE_PROBES_M]
            is_bare = sum(bare(p.x, p.y) for p in probes) >= len(probes) - 1
            last = s + HEDGE_STEP_M >= arc[-1] - 20
            if is_bare and start is None:
                start = s
            if start is not None and (not is_bare or last):
                if s - start >= HEDGE_MIN_RUN_M:
                    hedgerow(start, s, side)
                    hedge_runs += 1
                    hedge_metres += s - start
                start = None
            s += HEDGE_STEP_M
    stats["hedge_runs"] = hedge_runs
    stats["hedge_metres"] = round(hedge_metres)
    stats["hedge_shrubs"] = hedge_shrubs
    stats["hedge_trees"] = hedge_trees
    stats["hedge_loose_plants"] = loose_plants

    # ---- procedural cutout trees now show the impostors
    stats["cutout_materials_swapped"] = sum(
        imp.swap_image(f"mat_tree_cutout_{k}", f"tree_broadleaf_{k}.png") for k in range(3))

    # ---- verge: tall grass ribbon on both sides, scattered weeds behind it
    ribbon_quads = 0
    weeds = 0
    # Tall grass ~0.6-0.8 m in May. One broken ribbon per side: continuous double ribbons read
    # as a hedge-like wall in game; CSP GRASS_FX already grows short grass on the meadow.
    scale = 0.62
    def flush(run: list[tuple[Vector, float, float]], phase: float) -> int:
        for (a, za, sa), (b, zb, sb) in zip(run, run[1:], strict=False):
            ha = 1.25 * scale * (0.85 + 0.3 * (0.5 + 0.5 * math.sin(sa / 3.1)))
            hb = 1.25 * scale * (0.85 + 0.3 * (0.5 + 0.5 * math.sin(sb / 3.1)))
            u0, u1 = sa / (2.5 * scale) + phase, sb / (2.5 * scale) + phase
            grass.quad([Vector((a.x, a.y, za - 0.12)), Vector((b.x, b.y, zb - 0.12)),
                        Vector((b.x, b.y, zb - 0.12 + hb)), Vector((a.x, a.y, za - 0.12 + ha))],
                       (u0, 0.5, u1, 1.0))
        built = max(0, len(run) - 1)
        run.clear()
        return built

    for side, extra, phase in ((1, 0.0, 0.0), (-1, 0.0, 0.0)):
        run: list[tuple[Vector, float, float]] = []
        walked = 0.0
        gap = 0
        for i in range(1, len(points) - 1):
            walked += math.dist(points[i - 1][:2], points[i][:2])
            if i % 2:
                continue
            if gap > 0 or rng.random() < 0.09:  # mown or trodden stretches: 4-20 m without tall grass
                gap = gap - 1 if gap > 0 else rng.randint(1, 4)
                ribbon_quads += flush(run, phase)
                continue
            p, (_, n) = points[i], frames[i]
            offset = widths[i] / 2 + 0.75 + extra + 0.35 * math.sin(walked / 9.0 + side + 3 * phase)
            c = Vector((p[0] + n[0] * side * offset, p[1] + n[1] * side * offset, 0))
            z = ground(c.x, c.y)
            if z is None or not clear_of_road(c.x, c.y, 0.6) or blocked(c.x, c.y, z, 0.5):
                ribbon_quads += flush(run, phase)
                continue
            run.append((c, z, walked))
            if not extra and rng.random() < 0.45:  # wild weeds and flowering plants a little further out
                d = offset + rng.uniform(0.9, 4.5)
                w = Vector((p[0] + n[0] * side * d + rng.uniform(-1, 1),
                            p[1] + n[1] * side * d + rng.uniform(-1, 1), 0))
                zw = ground(w.x, w.y)
                if zw is not None and clear_of_road(w.x, w.y, 1.2) and not blocked(w.x, w.y, zw, 0.6):
                    h = rng.uniform(0.7, 1.3)
                    grass.xplant(w.x, w.y, zw, h, h * 0.5, rng.choice(imp.WEEDS), rng.uniform(0, math.pi), sink=0.08)
                    weeds += 1
        ribbon_quads += flush(run, phase)
    stats["verge_grass_quads"] = ribbon_quads
    stats["weeds"] = weeds

    triangles = sum(t.link(f"SCENERY_impostor_trees_{k}", tree_mats[k]) for k, t in enumerate(trees))
    triangles += sum(t.link(f"SCENERY_impostor_trees_olive_{k}", olive_mats[k]) for k, t in enumerate(olive_cards))
    stats["trees_replaced"] = replaced
    triangles += bushes.link("SCENERY_impostor_bushes", imp.material("mat_cutout_bushes", "bushes_atlas.png"))
    triangles += grass.link("SCENERY_impostor_verge", imp.material("mat_cutout_verge", "verge_atlas.png"))
    stats["triangles_added"] = triangles

    stats["meadow_faces"] = meadow_ground()
    return stats


def meadow_ground() -> int:
    """Meadow texture on every grass material of the ground, in world-planar UVs.

    With ``assets/surfaces/meadow_large.png`` (16 m, scripts/prepare_surface_textures.py)
    each grass variant gets its own scale and rotation, so the repeat of neighbouring
    zones never lines up; the 0.6 m verges get a gravel-to-grass strip along the road.
    """
    from .surface_adapter import tinted

    large = (imp.SURFACES / "meadow_large.png").is_file()
    if large:
        tile = imp.load_image("meadow_large.png", imp.SURFACES)
        # material: (repeat in m, rotation in degrees)
        repeat = {"mat_grass": (16.0, 23.0), "mat_sample_meadow": (16.0, 23.0),
                  "mat_grass_dry": (18.5, 61.0), "mat_grass_uplands": (21.0, -17.0),
                  "mat_backdrop_meadow": (40.0, 9.0)}
    else:  # the top-down bake is darker than lit ground in game
        tile = tinted(imp.load_image("meadow_tile.png"), "meadow_ground.png", (1.45, 1.45, 1.35))
        repeat = {"mat_grass": (4.0, 0.0), "mat_sample_meadow": (4.0, 0.0), "mat_grass_dry": (4.0, 0.0),
                  "mat_grass_uplands": (4.0, 0.0), "mat_backdrop_meadow": (7.0, 0.0)}
    tints = {"mat_grass_dry": (1.06, 0.98, 0.78), "mat_grass_uplands": (0.86, 0.94, 0.84),
             "mat_backdrop_meadow": (0.92, 0.98, 0.86)}
    for name in repeat:
        mat = bpy.data.materials.get(name)
        if mat is None:
            continue
        node = next(n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE")
        far = 1024 if name == "mat_backdrop_meadow" else None  # 40 m repeat, seen from afar
        node.image = (tinted(tile, name.removeprefix("mat_") + "_meadow.png", tints[name], size=far)
                      if name in tints else tile)
        node.interpolation = "Linear"
    verge = None
    if (imp.SURFACES / "verge_strip.png").is_file() and "mat_grass" in bpy.data.materials:
        verge = bpy.data.materials["mat_grass"].copy()
        verge.name = "mat_verge"
        node = next(n for n in verge.node_tree.nodes if n.type == "TEX_IMAGE")
        node.image = imp.load_image("verge_strip.png", imp.SURFACES)
        node.interpolation = "Linear"
    faces = 0
    for obj_name in ("3GRASS_terrain", "1GRASS_verge_L", "2GRASS_verge_R"):
        obj = bpy.data.objects.get(obj_name)
        if obj is None:
            continue
        mesh = obj.data
        uv = mesh.uv_layers.active.data
        slots = [repeat.get(m.name if m else "", (0.0, 0.0)) for m in mesh.materials]
        verge_slot = -1
        if verge is not None and obj_name != "3GRASS_terrain":
            mesh.materials.append(verge)
            verge_slot = len(mesh.materials) - 1
        left = obj_name.endswith("_L")
        for poly in mesh.polygons:
            if verge_slot >= 0 and mesh.materials[poly.material_index].name == "mat_grass":
                # Strip UVs from road_builder: u 0..1 across (1 at the asphalt on the left
                # verge, 0 on the right one), v = arc / 4 m. Texture: u = 0 at the asphalt, 8 m.
                poly.material_index = verge_slot
                for loop in poly.loop_indices:
                    u, v = uv[loop].uv
                    uv[loop].uv = (1.0 - u if left else u, v / 2.0)
                faces += 1
                continue
            size, angle = slots[poly.material_index]
            if not size:
                continue
            c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
            for loop in poly.loop_indices:
                co = mesh.vertices[mesh.loops[loop].vertex_index].co
                uv[loop].uv = ((co.x * c - co.y * s) / size, (co.x * s + co.y * c) / size)
            faces += 1
    return faces
