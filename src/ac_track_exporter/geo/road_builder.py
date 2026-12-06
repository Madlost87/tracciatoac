"""Build a drivable road scene (SceneSpec) from a :class:`Centerline`.

Produces, in Blender space (x east, y north, z up):

* ``1ROAD_main``        - carriageway ribbon, constant width;
* ``1GRASS_verge_L/R``  - grass verges, outer edge slightly lower;
* ``1WALL_rail_L/R``    - optional vertical barriers at the verge edge, facing the road;
* helpers (H-ORIENT: local +Y along the driving direction, start -> end).

Driving direction = order of the centerline points (``--reverse`` at import).
Left/right are relative to that direction.

Open (A->B) roads use the hill-climb convention: AC_AB_START_L/R after the
start, AC_AB_FINISH_L/R before the end, AC_HOTLAP_START_0 behind the start gate.
Loops keep AC_TIME_0 and AC_HOTLAP_START_0.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from ..core.diagnostics import Report
from ..core.model import TrackMetadata, Vec2, Vec3
from ..scenespec import PROCEDURAL_TEXTURES, SceneSpec, SpecHelper, SpecMesh, procedural_texture
from .centerline import Centerline


@dataclass(frozen=True)
class RoadOptions:
    verge_width_m: float = 3.0
    verge_drop_m: float = 0.10
    walls: bool = True
    wall_height_m: float = 0.8
    helper_height_m: float = 0.2
    widths_m: tuple[float, ...] | None = None


def _frames(points: list[Vec3], closed: bool) -> list[tuple[Vec2, Vec2]]:
    """Per-sample (unit tangent, unit left normal) in the XY plane."""
    n = len(points)
    out = []
    for i in range(n):
        if closed:
            a, b = points[i - 1], points[(i + 1) % n]
        else:
            a, b = points[max(i - 1, 0)], points[min(i + 1, n - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy)
        if length < 1e-9:
            raise ValueError(f"degenerate centerline at sample {i}")
        t = (dx / length, dy / length)
        out.append((t, (-t[1], t[0])))
    return out


def _offset(p: Vec3, normal: Vec2, dist: float, dz: float = 0.0) -> Vec3:
    return (p[0] + normal[0] * dist, p[1] + normal[1] * dist, p[2] + dz)


def _strip(
    name: str,
    material: str,
    inner: list[Vec3],
    outer: list[Vec3],
    closed: bool,
    arc: list[float],
    texel_m: float,
    inner_is_left: bool,
) -> SpecMesh:
    """Quad strip between two parallel polylines, faces oriented upwards (+Z).

    ``inner_is_left``: whether ``inner`` lies to the LEFT of ``outer`` w.r.t. the
    driving direction; it decides the vertex order so normals point up.
    """
    n = len(inner)
    pos: list[Vec3] = []
    for a, b in zip(inner, outer, strict=True):
        pos.extend((a, b))
    faces: list[tuple[int, ...]] = []
    uvs: list[tuple[Vec2, ...]] = []
    segs = n if closed else n - 1
    for i in range(segs):
        j = (i + 1) % n
        v0 = arc[i] / texel_m
        v1 = (arc[i] + math.dist(inner[i][:2], inner[j][:2]) if closed and j == 0 else arc[j]) / texel_m
        li, ri, lj, rj = 2 * i, 2 * i + 1, 2 * j, 2 * j + 1  # l = inner, r = outer
        if inner_is_left:
            faces.append((li, ri, rj, lj))
            uvs.append(((0.0, v0), (1.0, v0), (1.0, v1), (0.0, v1)))
        else:
            faces.append((ri, li, lj, rj))
            uvs.append(((0.0, v0), (1.0, v0), (1.0, v1), (0.0, v1)))
    return SpecMesh(name, material, pos, faces, uvs)


ROAD_COLUMNS = 4  # quads across the carriageway (5 vertices per cross-section)
MAX_TWIST_STEP_M = 0.25  # max lateral swing of the road edge between two sub-sections


def _lerp3(a: Vec3, b: Vec3, t: float) -> Vec3:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def _road_surface(
    left: list[Vec3],
    right: list[Vec3],
    frames: list[tuple[Vec2, Vec2]],
    halves: list[float],
    closed: bool,
    arc: list[float],
    texel_m: float,
) -> SpecMesh:
    """Carriageway as a fine grid that follows the bilinear surface between sections.

    A single quad per 2 m section is non-planar in a curve (its two rungs are not
    parallel), so its triangle diagonal folds the asphalt: in hairpins the wheels feel
    a jolt at every section. Here each section is cut into ``ROAD_COLUMNS`` columns and,
    where the cross-section turns, into enough sub-sections that the road edge swings
    by at most ``MAX_TWIST_STEP_M``. The sub-vertices lie on the straight edges and the
    straight rungs of the original strip, so the outline (shared with the verges), the
    heights at every section and the flat cross-section are unchanged.
    """
    n = len(left)
    segs = n if closed else n - 1
    rows: list[tuple[Vec3, Vec3, float]] = []  # (left, right, arc) of every rung, in order
    for i in range(segs):
        j = (i + 1) % n
        a0 = math.atan2(frames[i][0][1], frames[i][0][0])
        a1 = math.atan2(frames[j][0][1], frames[j][0][0])
        turn = abs((a1 - a0 + math.pi) % math.tau - math.pi)
        steps = max(1, min(8, math.ceil(turn * max(halves[i], halves[j]) / MAX_TWIST_STEP_M)))
        s1 = arc[i] + math.dist(left[i][:2], left[j][:2]) if closed and j == 0 else arc[j]
        for k in range(steps):
            t = k / steps
            rows.append((_lerp3(left[i], left[j], t), _lerp3(right[i], right[j], t), arc[i] + (s1 - arc[i]) * t))
    if not closed:
        rows.append((left[-1], right[-1], arc[-1]))
    cols = ROAD_COLUMNS
    pos: list[Vec3] = []
    for lft, rgt, _ in rows:
        pos.extend(_lerp3(lft, rgt, c / cols) for c in range(cols + 1))
    faces: list[tuple[int, ...]] = []
    uvs: list[tuple[Vec2, ...]] = []
    nrows = len(rows)
    for r in range(nrows if closed else nrows - 1):
        q = (r + 1) % nrows
        v0 = rows[r][2] / texel_m
        v1 = (rows[r][2] + math.dist(rows[r][0][:2], rows[q][0][:2]) if closed and q == 0 else rows[q][2]) / texel_m
        for c in range(cols):
            a, b = r * (cols + 1) + c, q * (cols + 1) + c
            u0, u1 = c / cols, (c + 1) / cols
            faces.append((a, a + 1, b + 1, b))  # left -> right, then forward: normal up
            uvs.append(((u0, v0), (u1, v0), (u1, v1), (u0, v1)))
    return SpecMesh("1ROAD_main", "mat_road", pos, faces, uvs)


def _wall(name: str, base: list[Vec3], closed: bool, arc: list[float], height: float, faces_right: bool) -> SpecMesh:
    """Vertical strip on ``base``; its front faces the right (``faces_right``) or the left."""
    n = len(base)
    pos: list[Vec3] = []
    for p in base:
        pos.extend((p, (p[0], p[1], p[2] + height)))
    faces: list[tuple[int, ...]] = []
    uvs: list[tuple[Vec2, ...]] = []
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        b0, t0, b1, t1 = 2 * i, 2 * i + 1, 2 * j, 2 * j + 1
        u0, u1 = arc[i] / 4.0, (arc[i] + math.dist(base[i][:2], base[j][:2])) / 4.0
        if faces_right:
            faces.append((b0, b1, t1, t0))
            uvs.append(((u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0)))
        else:
            faces.append((b0, t0, t1, b1))
            uvs.append(((u0, 0.0), (u0, 1.0), (u1, 1.0), (u1, 0.0)))
    return SpecMesh(name, "mat_wall", pos, faces, uvs)


def _arc_lengths(points: list[Vec3]) -> list[float]:
    s = [0.0]
    for a, b in zip(points, points[1:], strict=False):
        s.append(s[-1] + math.dist(a[:2], b[:2]))
    return s


def _sample_at(points: list[Vec3], arc: list[float], s: float) -> int:
    """Index of the first sample at arc length >= s."""
    for i, v in enumerate(arc):
        if v >= s:
            return i
    return len(points) - 1


def road_scene(cl: Centerline, options: RoadOptions | None = None, report: Report | None = None) -> SceneSpec:
    opt = options or RoadOptions()
    report = report if report is not None else Report()
    pts = cl.points
    if len(pts) < 3:
        raise ValueError("centerline too short")
    frames = _frames(pts, cl.closed)
    widths = opt.widths_m if opt.widths_m is not None else (cl.width_m,) * len(pts)
    if len(widths) != len(pts) or any(not math.isfinite(w) or not 2.0 <= w <= 30.0 for w in widths):
        raise ValueError("road widths need one finite value between 2 and 30 m per centerline sample")
    halves = [w / 2.0 for w in widths]
    half = cl.width_m / 2.0
    arc = _arc_lengths(pts)
    left = [_offset(p, f[1], h) for p, f, h in zip(pts, frames, halves, strict=True)]
    right = [_offset(p, f[1], -h) for p, f, h in zip(pts, frames, halves, strict=True)]
    left_out = [
        _offset(p, f[1], h + opt.verge_width_m, -opt.verge_drop_m)
        for p, f, h in zip(pts, frames, halves, strict=True)
    ]
    right_out = [
        _offset(p, f[1], -h - opt.verge_width_m, -opt.verge_drop_m)
        for p, f, h in zip(pts, frames, halves, strict=True)
    ]
    meshes = [
        _road_surface(left, right, frames, halves, cl.closed, arc, cl.width_m),
        _strip("1GRASS_verge_L", "mat_grass", left_out, left, cl.closed, arc, 4.0, inner_is_left=True),
        _strip("2GRASS_verge_R", "mat_grass", right, right_out, cl.closed, arc, 4.0, inner_is_left=True),
    ]
    if opt.walls:
        meshes.append(_wall("1WALL_rail_L", left_out, cl.closed, arc, opt.wall_height_m, faces_right=True))
        meshes.append(_wall("2WALL_rail_R", right_out, cl.closed, arc, opt.wall_height_m, faces_right=False))
    else:
        report.warning("ROAD_NO_WALLS", "no barriers: cars can leave the modelled area and fall")

    total = arc[-1]
    if total < 120.0:
        raise ValueError(f"road too short for start/timing helpers ({total:.0f} m < 120 m)")

    def helper(name: str, s: float, lateral: float = 0.0) -> SpecHelper:
        i = _sample_at(pts, arc, s)
        t, nrm = frames[i]
        loc = _offset(pts[i], nrm, lateral, opt.helper_height_m)
        return SpecHelper(name, loc, math.atan2(-t[0], t[1]))

    def gate(s: float) -> float:
        """Lateral offset of a timing post: 1 m outside the road edge at ``s``."""
        return halves[_sample_at(pts, arc, s)] + 1.0

    helpers = [
        helper("AC_PIT_0", 10.0, -half / 2),
        helper("AC_START_0", 20.0),
    ]
    if cl.closed:
        helpers += [
            helper("AC_TIME_0_L", 40.0, gate(40.0)),
            helper("AC_TIME_0_R", 40.0, -gate(40.0)),
            helper("AC_HOTLAP_START_0", 5.0),
        ]
    else:
        # Point-to-point convention of the hill-climb tracks (Trento-Bondone, Pikes Peak):
        # AC_AB_START/FINISH gates time the run from A to B; no lap gate is needed.
        end = total - 30.0
        helpers += [
            helper("AC_HOTLAP_START_0", 20.0),
            helper("AC_AB_START_L", 40.0, gate(40.0)),
            helper("AC_AB_START_R", 40.0, -gate(40.0)),
            helper("AC_AB_FINISH_L", end, gate(end)),
            helper("AC_AB_FINISH_R", end, -gate(end)),
        ]

    textures = {f"{k}.png": procedural_texture(k) for k in PROCEDURAL_TEXTURES}
    mat_tex = {"mat_road": "road.png", "mat_grass": "grass.png", "mat_wall": "wall.png"}
    return SceneSpec(meshes, helpers, textures, mat_tex)


def road_metadata(cl: Centerline, slug: str, name: str, author: str = "") -> TrackMetadata:
    attribution = str(cl.source.get("attribution", ""))
    kind = "loop" if cl.closed else "point-to-point"
    description = f"Road generated by ac_track_exporter ({kind}, {cl.length_m / 1000:.2f} km)."
    if attribution:
        description += f" Road geometry: {attribution}."
    return TrackMetadata(
        slug=slug,
        name=name,
        description=description,
        author=author,
        length_m=round(cl.length_m),
        width=f"{cl.width_m:g}",
        pitboxes=1,
        run="loop" if cl.closed else "A to B",
        tags=("road", "openstreetmap") if attribution else ("road",),
        geotags=(cl.origin_lat, cl.origin_lon),
    )
