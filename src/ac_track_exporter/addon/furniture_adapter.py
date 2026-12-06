"""Street furniture along the route (assets/mizzole-furniture-streetview.json).

Rows marked ``street_view`` were seen there (apr 2026 imagery unless noted); rows marked
``placed`` stand where nothing was seen but such things belong: lay-bys, yards, drives and
village edges, at least 1.5 m from the carriageway, never on the outside of a bend.

All objects are low-poly boxes and prisms on one 512 px atlas
(assets/props/roadside_props.png, layout in ``track.props_atlas``); curve chevrons reuse
the existing ``mat_curve_chevron``. Objects:

* ``SCENERY_props_heavy``: dumpsters, glass bells, cabinets, the shrine (collision walls);
* ``SCENERY_pole_lamps``: street-lamp poles (collision posts);
* ``SCENERY_props_light``: signs, bins, benches, mirror, lamp heads (no collision);
* ``SCENERY_props_chevrons``: modular curve delineators;
* ``SCENERY_props_led_red`` / ``SCENERY_props_led_green``: organisers' marker lights on short posts,
  own materials so CSP can light them at night (``mizzole_lighting``);
* ``SCENERY_props_fire_glow``: the embers inside the fans' fire barrels (the drums are heavy props);
* ``SCENERY_props_sponsor_*``: sponsor banners on two stakes and square boards on a post, each sponsor
  its own texture in assets/sponsors/ (``scripts/make_sponsor_textures.py``);
* ``flare`` rows draw nothing: they mark where fans hold a coloured smoke flare, which CSP draws
  (``Particles_Flare`` in ``mizzole_lighting``).

``place_furniture`` also returns ``night``: where every lamp head, marker light and barrel ended
up (Blender metres), so the CSP lights sit exactly on the meshes.
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable
from pathlib import Path
from typing import Any

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from ..core.model import Vec3
from ..track.mizzole_lighting import FLARE_RGB
from ..track.props_atlas import region_uv, swatch_uv
from . import impostors as imp
from .fence_adapter import PROPS, Route, ground_bvh

UV = tuple[float, float, float, float]
KINDS = ("dumpster", "glass_bell", "bins", "pole_bin", "bench", "mirror", "place_sign", "warning_sign",
         "direction_sign", "pedestrian_sign", "chevron", "cabinet", "meter_box", "shrine", "lamp", "led",
         "fire_barrel", "sponsor", "flare")
HEAVY = {"dumpster", "glass_bell", "cabinet", "shrine", "fire_barrel"}
LED_COLOURS = ("red", "green")
# Night materials: separate names, same atlas; CSP adds the glow (MATERIAL_ADJUSTMENT on ksEmissive).
GLOW_MATERIALS = {"led_red": "mat_led_red", "led_green": "mat_led_green", "fire_glow": "mat_fire_glow"}
SPONSORS_DIR = PROPS.parent / "sponsors"
# variant -> (texture, shape): banner 2.6 x 1.3 m on two stakes, board 0.9 m square on a post
SPONSORS = {"md_banner": ("sponsor_md_banner.png", "banner"),
            "sempre_se": ("sponsor_sempre_se.png", "banner"),
            "md_logo": ("sponsor_md_logo.png", "board")}
FLARE_COLOURS = tuple(FLARE_RGB)
BANNER_W, BANNER_H, BANNER_FOOT = 2.6, 1.3, 0.35
OBSTACLES = ("CONTEXT_buildings", "CONTEXT_facades", "CONTEXT_walls", "CONTEXT_concrete", "SCENERY_START_",
             "SCENERY_FINISH_", "SCENERY_Mizzole_", "SCENERY_sample_stone", "SCENERY_sample_plaster",
             "SCENERY_sample_concrete", "SCENERY_drystone_wall", "SCENERY_fence_", "SCENERY_boundary_")


def layout_path() -> Path | None:
    return next((p / "assets" / "mizzole-furniture-streetview.json" for p in Path(__file__).resolve().parents
                 if (p / "assets" / "mizzole-furniture-streetview.json").is_file()), None)


def load_layout(path: Path, length_m: float) -> list[dict[str, Any]]:
    rows = json.loads(path.read_text(encoding="utf-8"))
    for row in rows:
        if row["kind"] not in KINDS or row["side"] not in ("left", "right"):
            raise ValueError(f"Invalid furniture row {row}")
        if row.get("source") not in ("street_view", "placed"):
            raise ValueError(f"Furniture row without source {row}")
        if row["kind"] == "led" and row.get("variant") not in LED_COLOURS:
            raise ValueError(f"Marker light without colour {LED_COLOURS}: {row}")
        if row["kind"] == "sponsor" and row.get("variant") not in SPONSORS:
            raise ValueError(f"Sponsor must be one of {tuple(SPONSORS)}: {row}")
        if row["kind"] == "flare" and row.get("variant") not in FLARE_COLOURS:
            raise ValueError(f"Flare colour must be one of {tuple(FLARE_COLOURS)}: {row}")
        if not 0 <= float(row["station_m"]) < length_m - 1:
            raise ValueError(f"Furniture row beyond the {length_m:.0f} m route: {row}")
    return list(rows)


class Batch:
    """Single-sided polygons with per-corner UVs."""

    def __init__(self) -> None:
        self.verts: list[tuple[float, float, float]] = []
        self.faces: list[tuple[int, ...]] = []
        self.uvs: list[float] = []

    def poly(self, points: list[Vector], uvs: list[tuple[float, float]]) -> None:
        first = len(self.verts)
        self.verts.extend((p.x, p.y, p.z) for p in points)
        self.faces.append(tuple(range(first, first + len(points))))
        for uv in uvs:
            self.uvs.extend(uv)

    def quad(self, p: list[Vector], rect: UV, flip_u: bool = False) -> None:
        u0, v0, u1, v1 = rect
        if flip_u:
            u0, u1 = u1, u0
        self.poly(p, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])

    def link(self, name: str, mat: bpy.types.Material) -> int:
        if not self.faces:
            return 0
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        layer = mesh.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", self.uvs)
        mesh.materials.append(mat)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return sum(len(f) - 2 for f in self.faces)


class Local:
    """Right-handed frame at a ground point: x along the road, y away from it, z up."""

    def __init__(self, origin: Vector, along: Vector, outward: Vector) -> None:
        self.o, self.x, self.y = origin, along, outward

    def __call__(self, x: float, y: float, z: float) -> Vector:
        return self.o + self.x * x + self.y * y + Vector((0, 0, z))

    def box(self, b: Batch, cx: float, cy: float, z0: float, z1: float, sx: float, sy: float,
            front: UV, other: UV | None = None, top: UV | None = None, back: UV | None = None) -> None:
        """Five faces (no bottom); ``front`` faces the road (-y)."""
        other = other or front
        x0, x1, y0, y1 = cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2
        p = self
        b.quad([p(x0, y0, z0), p(x1, y0, z0), p(x1, y0, z1), p(x0, y0, z1)], front)
        b.quad([p(x1, y1, z0), p(x0, y1, z0), p(x0, y1, z1), p(x1, y1, z1)], back or other)
        b.quad([p(x0, y1, z0), p(x0, y0, z0), p(x0, y0, z1), p(x0, y1, z1)], other)
        b.quad([p(x1, y0, z0), p(x1, y1, z0), p(x1, y1, z1), p(x1, y0, z1)], other)
        b.quad([p(x0, y0, z1), p(x1, y0, z1), p(x1, y1, z1), p(x0, y1, z1)], top or other)

    def prism(self, b: Batch, cx: float, cy: float, z0: float, z1: float, r: float, sides: int,
              wrap: UV, cap: UV, apex: float = 0.0) -> None:
        """Vertical n-gon; ``wrap`` goes once around; a flat top or a cone ``apex`` m high."""
        u0, v0, u1, v1 = wrap
        ring = [(cx + r * math.cos(k * math.tau / sides - math.pi / 2),
                 cy + r * math.sin(k * math.tau / sides - math.pi / 2)) for k in range(sides + 1)]
        for k in range(sides):
            (xa, ya), (xb, yb) = ring[k], ring[k + 1]
            ua, ub = u0 + (u1 - u0) * k / sides, u0 + (u1 - u0) * (k + 1) / sides
            b.poly([self(xa, ya, z0), self(xb, yb, z0), self(xb, yb, z1), self(xa, ya, z1)],
                   [(ua, v0), (ub, v0), (ub, v1), (ua, v1)])
        cu, cv = (cap[0] + cap[2]) / 2, (cap[1] + cap[3]) / 2
        for k in range(sides):
            (xa, ya), (xb, yb) = ring[k], ring[k + 1]
            b.poly([self(xa, ya, z1), self(xb, yb, z1), self(cx, cy, z1 + apex)], [(cu, cv)] * 3)


def panel(b: Batch, centre: Vector, right: Vector, width: float, height: float, rect: UV,
          back: UV | None, flip_u: bool = False) -> None:
    """Vertical sign face looking against ``right x up``; optional plain back."""
    up = Vector((0, 0, height / 2))
    r = right * (width / 2)
    face = [centre - r - up, centre + r - up, centre + r + up, centre - r + up]
    b.quad(face, rect, flip_u)
    if back is not None:
        b.quad([face[1], face[0], face[3], face[2]], back)


def triangle_sign(b: Batch, centre: Vector, right: Vector, side_m: float, apex_px: tuple[float, float],
                  base_px: float, half_px: float, back: UV, flip_u: bool) -> None:
    """Equilateral warning triangle, point up, UVs from atlas pixel coordinates."""
    h = side_m * math.sqrt(3) / 2
    top = centre + Vector((0, 0, h * 2 / 3))
    left = centre - right * (side_m / 2) - Vector((0, 0, h / 3))
    rgt = centre + right * (side_m / 2) - Vector((0, 0, h / 3))
    ax, ay = apex_px

    def uv(x: float, y: float) -> tuple[float, float]:
        return (x / 512, 1 - y / 512)

    lu, ru = (ax + half_px, ax - half_px) if flip_u else (ax - half_px, ax + half_px)
    b.poly([left, rgt, top], [uv(lu, base_px), uv(ru, base_px), uv(ax, ay)])
    c = ((back[0] + back[2]) / 2, (back[1] + back[3]) / 2)
    b.poly([rgt, left, top], [c, c, c])


def place_furniture(points: list[Vec3], widths: tuple[float, ...],
                    nearest: Callable[[float, float, float], tuple[float, float, int]]) -> dict[str, Any]:
    path = layout_path()
    if path is None or not (PROPS / "roadside_props.png").is_file():
        return {}
    route = Route(points, widths)
    rows = load_layout(path, route.length)
    ground = ground_bvh()
    obstacle_verts: list[Vector] = []
    obstacle_faces: list[tuple[int, ...]] = []
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH" and obj.name.startswith(OBSTACLES):
            offset = len(obstacle_verts)
            obstacle_verts.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
            obstacle_faces.extend(tuple(offset + i for i in p.vertices) for p in obj.data.polygons)
    obstacles = BVHTree.FromPolygons(obstacle_verts, obstacle_faces) if obstacle_faces else None

    mat = bpy.data.materials["mat_grass"].copy()
    mat.name = "mat_roadside_props"
    node = next(n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE")
    node.image = imp.load_image("roadside_props.png", PROPS)
    node.interpolation = "Linear"
    chevron_mat = bpy.data.materials.get("mat_curve_chevron")

    batches = {key: Batch() for key in ("heavy", "light", "pole", "chevron", *GLOW_MATERIALS,
                                        *(f"sponsor_{v}" for v in SPONSORS))}
    stats: dict[str, Any] = {"placed": 0, "skipped": [], "moved": 0, "by_kind": {}, "night": []}
    metal, dark, galv = region_uv("metal"), swatch_uv("dark_grey"), swatch_uv("galvanised")

    def turn_at(s: float) -> int:
        """+1 if the road bends left over the next ~40 m, -1 if right."""
        _, ta, _, _ = route.at(max(0.0, s - 10))
        _, tb, _, _ = route.at(min(route.length, s + 30))
        return 1 if ta.x * tb.y - ta.y * tb.x > 0 else -1

    for row in rows:
        kind, s = row["kind"], float(row["station_m"])
        side = 1 if row["side"] == "left" else -1
        gap = float(row.get("gap_m", 1.5))
        variant = row.get("variant", "")
        footprint = 0.15 if kind in ("chevron", "warning_sign", "pedestrian_sign", "mirror", "pole_bin",
                                     "lamp", "place_sign", "direction_sign", "meter_box", "led") else 0.6
        if kind == "sponsor" and SPONSORS.get(variant, ("", ""))[1] == "banner":
            footprint = BANNER_W / 2  # the whole banner keeps clear of walls and fences
        spot = None
        for extra in (0.0, 0.8, 1.6):
            p = route.offset(s, side, gap + extra)
            hit = ground.ray_cast(Vector((p.x, p.y, p.z + 300)), Vector((0, 0, -1)), 600)[0]
            if hit is None:
                continue
            distance, _, j = nearest(p.x, p.y, 30)
            if distance < widths[j] / 2 + 0.3:
                continue
            if obstacles is not None and obstacles.find_nearest(Vector((p.x, p.y, hit.z + 0.7)), footprint)[0]:
                continue
            spot = Vector((p.x, p.y, hit.z))
            stats["moved"] += 1 if extra else 0
            break
        if spot is None:
            stats["skipped"].append(f"{kind}@{s:.0f}{row['side'][0].upper()}")
            continue
        _, tangent, normal, _ = route.at(s)
        outward = normal * side
        frame = Local(spot, tangent * side, outward)
        # signs face the approaching driver, looking back 20 m along the road
        approach = route.at(max(0.0, s - 20))[0]
        facing = Vector((spot.x - approach.x, spot.y - approach.y, 0))
        facing = facing.normalized() if facing.length > 1e-3 else tangent
        if variant == "reverse":
            facing = -facing
        if kind == "sponsor":  # along the verge, turned 25 deg towards the approaching driver
            facing = (outward * math.cos(math.radians(25)) + tangent * math.sin(math.radians(25))).normalized()
        right = Vector((facing.y, -facing.x, 0))
        target = batches["heavy" if kind in HEAVY else "light"]
        _build(kind, variant, frame, spot, right, side, turn_at(s), target, batches, metal, dark, galv)
        source = {"led": (0.0, 0.0, 0.95), "fire_barrel": (0.0, 0.0, 1.0), "flare": (0.0, 0.0, 1.4)}.get(kind)
        if kind == "lamp":  # under the head at the end of the arm
            source = (0.0, -(float(variant) if variant else 0.7), 7.7)
        if source is not None:
            head = frame(*source)
            stats["night"].append({"kind": kind, "variant": variant, "station_m": s, "side": side,
                                   "position": (head.x, head.y, head.z), "outward": (outward.x, outward.y)})
        stats["placed"] += 1
        stats["by_kind"][kind] = stats["by_kind"].get(kind, 0) + 1

    triangles = batches["heavy"].link("SCENERY_props_heavy", mat)
    triangles += batches["light"].link("SCENERY_props_light", mat)
    triangles += batches["pole"].link("SCENERY_pole_lamps", mat)
    if chevron_mat is not None:
        triangles += batches["chevron"].link("SCENERY_props_chevrons", chevron_mat)
    for key, name in GLOW_MATERIALS.items():
        if batches[key].faces:
            glow = mat.copy()
            glow.name = name
            triangles += batches[key].link(f"SCENERY_props_{key}", glow)
    for variant, (texture, _) in SPONSORS.items():
        batch = batches[f"sponsor_{variant}"]
        if batch.faces and (SPONSORS_DIR / texture).is_file():
            sponsor = mat.copy()
            sponsor.name = f"mat_sponsor_{variant}"
            node = next(n for n in sponsor.node_tree.nodes if n.type == "TEX_IMAGE")
            node.image = imp.load_image(texture, SPONSORS_DIR)
            triangles += batch.link(f"SCENERY_props_sponsor_{variant}", sponsor)
    stats["triangles"] = triangles
    return stats


def _build(kind: str, variant: str, f: Local, spot: Vector, right: Vector, side: int, turn: int,
           b: Batch, batches: dict[str, Batch], metal: UV, dark: UV, galv: UV) -> None:
    light = batches["light"]

    def post(x: float, y: float, height: float, size: float = 0.06, into: Batch | None = None) -> None:
        f.box(into or light, x, y, -0.3, height, size, size, metal, top=galv)

    toward_driver = Vector((right.y, -right.x, 0))

    def sign_centre(height: float) -> Vector:
        """Sign faces stand 5 cm in front of their posts (posts are at most 8 cm thick)."""
        return spot + toward_driver * 0.05 + Vector((0, 0, height))

    if kind == "dumpster":  # side-loading 3200 l bin, long side to the road
        f.box(b, 0, 0.62, -0.05, 1.42, 1.75, 1.2, region_uv("dumpster_side"), swatch_uv("bin_grey"))
        f.box(b, 0, 0.62, 1.42, 1.55, 1.82, 1.26, swatch_uv("dark_grey"))
    elif kind == "glass_bell":
        f.prism(b, 0, 0.8, -0.05, 1.55, 0.72, 8, region_uv("glass_bell"), swatch_uv("glass_green"), apex=0.3)
        f.box(b, 0, 0.8, 1.8, 2.05, 0.12, 0.12, swatch_uv("dark_grey"))
    elif kind == "bins":  # door-to-door wheelie bins
        colours = ("bin_grey", "yellow", "blue", "brown") if not variant else tuple(variant.split(","))
        for k, colour in enumerate(colours[:4]):
            x = (k - (len(colours[:4]) - 1) / 2) * 0.62
            f.box(b, x, 0.35, -0.03, 0.98, 0.5, 0.56, swatch_uv(colour))
            f.box(b, x, 0.33, 0.98, 1.04, 0.53, 0.62, swatch_uv(colour))
    elif kind == "pole_bin":
        post(0, 0.1, 1.15, 0.06)
        f.prism(b, 0, -0.12, 0.6, 1.02, 0.2, 8, region_uv("pole_bin"), swatch_uv("black"))
    elif kind == "bench":
        slats = region_uv("wood_slats")
        f.box(b, 0, 0.3, 0.42, 0.47, 1.8, 0.44, slats, top=slats)
        f.box(b, 0, 0.55, 0.55, 0.95, 1.8, 0.05, slats, back=slats)
        for x in (-0.75, 0.75):
            f.box(b, x, 0.4, -0.05, 0.42, 0.06, 0.5, swatch_uv("dark_grey"))
            f.box(b, x, 0.57, 0.42, 0.95, 0.05, 0.05, swatch_uv("dark_grey"))
    elif kind == "mirror":
        post(0, 0.0, 2.75, 0.08)
        c = sign_centre(2.45)
        r = 0.42
        rim = [c + right * (r * math.cos(a)) + Vector((0, 0, r * math.sin(a)))
               for a in (k * math.tau / 12 for k in range(12))]
        u0, v0, u1, v1 = region_uv("mirror")
        uc, vc, ru, rv = (u0 + u1) / 2, (v0 + v1) / 2, (u1 - u0) / 2 * 0.95, (v1 - v0) / 2 * 0.95
        for k in range(12):
            a, bb = k * math.tau / 12, (k + 1) * math.tau / 12
            b.poly([c, rim[k], rim[(k + 1) % 12]],
                   [(uc, vc), (uc + ru * math.cos(a), vc + rv * math.sin(a)),
                    (uc + ru * math.cos(bb), vc + rv * math.sin(bb))])
            b.poly([c, rim[(k + 1) % 12], rim[k]], [((dark[0] + dark[2]) / 2, (dark[1] + dark[3]) / 2)] * 3)
    elif kind == "place_sign":
        region = {"castagne": "place_castagne", "bisano": "place_bisano",
                  "mizzole_end": "place_mizzole_end"}[variant]
        for k in (-1, 1):
            p = spot + right * (0.55 * k)
            Local(p, f.x, f.y).box(light, 0, 0, -0.3, 2.05, 0.05, 0.05, metal, top=galv)
        panel(b, sign_centre(1.78), right, 1.45, 0.5, region_uv(region), metal)
    elif kind == "warning_sign":
        post(0, 0, 2.45)
        if variant == "generic":
            triangle_sign(b, sign_centre(2.0), right, 0.9, (160, 451), 501, 29, metal, False)
        else:  # curve: the pictogram bends right; mirror it for a left bend
            triangle_sign(b, sign_centre(2.0), right, 0.9, (320, 6), 106, 58, metal, turn > 0)
    elif kind == "direction_sign":
        big = variant != "small"
        width, height = (1.9, 1.25) if big else (1.0, 0.65)
        for k in (-1, 1):
            p = spot + right * (width * 0.33 * k)
            Local(p, f.x, f.y).box(light, 0, 0, -0.3, 1.5 + height, 0.07, 0.07, metal, top=galv)
        panel(b, sign_centre(1.5 + height / 2), right, width, height, region_uv("direction_blue"), metal)
    elif kind == "pedestrian_sign":
        post(0, 0, 2.6)
        panel(b, sign_centre(2.25), right, 0.6, 0.6, region_uv("pedestrian_sign"), metal)
    elif kind == "chevron":  # 60 x 60 cm module, arrow towards the bend
        chev = batches["chevron"]
        post(0, 0, 1.0, 0.05)
        c = sign_centre(1.27)
        r = right * 0.3
        up = Vector((0, 0, 0.3))
        u0, u1 = (0.0, 0.5) if turn < 0 else (0.5, 0.0)  # the texture's arrows point right
        chev.poly([c - r - up, c + r - up, c + r + up, c - r + up], [(u0, 0), (u1, 0), (u1, 1), (u0, 1)])
        light.quad([c + r - up, c - r - up, c - r + up, c + r + up], dark)
    elif kind == "cabinet":  # utility cabinet, doors to the road
        white = variant == "white"
        other = swatch_uv("white") if white else swatch_uv("cabinet")
        f.box(b, 0, 0.2, -0.05, 1.25, 0.85, 0.36, region_uv("cabinet_front"), other)
        f.box(b, 0, 0.2, -0.15, 0.0, 0.95, 0.46, swatch_uv("concrete"))
    elif kind == "meter_box":
        post(0, 0.12, 1.3, 0.08)
        f.box(light, 0, 0.0, 0.85, 1.35, 0.42, 0.24, region_uv("cabinet_front"), swatch_uv("cabinet"))
    elif kind == "shrine":  # capitello votivo, niche towards the road
        plaster, roof = swatch_uv("plaster"), swatch_uv("terracotta")
        f.box(b, 0, 0.5, -0.1, 0.45, 1.05, 0.85, swatch_uv("concrete"))
        f.box(b, 0, 0.5, 0.45, 2.0, 0.9, 0.7, region_uv("shrine_front"), plaster)
        # gable roof, ridge across the road
        b.quad([f(0.6, 0.0, 1.95), f(0.6, 1.0, 1.95), f(0, 1.0, 2.35), f(0, 0.0, 2.35)], roof)
        b.quad([f(-0.6, 1.0, 1.95), f(-0.6, 0.0, 1.95), f(0, 0.0, 2.35), f(0, 1.0, 2.35)], roof)
        for y, order in ((0.0, (-1, 1)), (1.0, (1, -1))):
            b.poly([f(order[0] * 0.6, y, 1.95), f(order[1] * 0.6, y, 1.95), f(0, y, 2.35)],
                   [((plaster[0] + plaster[2]) / 2, (plaster[1] + plaster[3]) / 2)] * 3)
    elif kind == "lamp":  # 8 m pole, arm over the verge, head at ~7.8 m (LAMP_HEAD_M)
        reach = float(variant) if variant else 0.7
        f.box(batches["pole"], 0, 0, -0.3, 8.0, 0.16, 0.16, metal, top=galv)
        f.box(light, 0, -reach / 2, 7.86, 7.94, 0.06, reach, metal)
        f.box(light, 0, -reach, 7.72, 7.9, 0.3, 0.6, swatch_uv("dark_grey"), top=galv)
    elif kind == "led":  # organisers' marker light: 1 m stake, 10 cm lens on top
        post(0, 0, 0.9, 0.04)
        f.box(batches[f"led_{variant}"], 0, 0, 0.9, 1.0, 0.1, 0.1, swatch_uv("white"))
    elif kind == "fire_barrel":  # 200 l steel drum, open top, embers 10 cm below the rim
        rust = swatch_uv("brown")
        f.prism(b, 0, 0, 0.0, 0.88, 0.29, 10, rust, swatch_uv("black"))
        # glowing heap of embers just proud of the rim (the drum's own lid stays hidden under it)
        f.prism(batches["fire_glow"], 0, 0, 0.8, 0.89, 0.26, 10, swatch_uv("orange"), swatch_uv("orange"),
                apex=0.12)
    elif kind == "sponsor":
        _, shape = SPONSORS[variant]
        into = batches[f"sponsor_{variant}"]
        # back of the print: the texture's own border colour (a corner texel)
        back = (0.004, 0.004, 0.006, 0.006)
        if shape == "banner":  # PVC banner tied to two wooden stakes
            for k in (-1, 1):
                p = spot + right * (BANNER_W / 2 * k) - toward_driver * 0.04
                Local(p, f.x, f.y).box(light, 0, 0, -0.3, BANNER_FOOT + BANNER_H + 0.1, 0.05, 0.05,
                                       swatch_uv("brown"), top=swatch_uv("brown"))
            panel(into, sign_centre(BANNER_FOOT + BANNER_H / 2) - toward_driver * 0.04, right,
                  BANNER_W, BANNER_H, (0.0, 0.0, 1.0, 1.0), back)
        else:  # square board on a post
            post(0, 0, 2.35, 0.07)
            panel(into, sign_centre(1.8), right, 0.9, 0.9, (0.0, 0.0, 1.0, 1.0), back)
    # "flare": nothing to draw, CSP adds the smoke at the night/FX source
