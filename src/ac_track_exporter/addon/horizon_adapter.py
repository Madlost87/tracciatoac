"""Low-poly horizon skirt around the terrain grid, so no sky shows below the skyline.

The playable terrain is a rectangle (track bounds + 1 km). Beyond it the skirt runs
outwards in rings to ~8 km. The first ring copies the terrain's outer boundary exactly
(no cracks); outer rings use the regional background DTM where it exists and otherwise
an approximate regional profile: the Lessini hills rise to the north, the Adige plain
lies to the south. The last ring is a closing ridge kept above the highest eye point of
the road (the distant hazy range; on clear days the Apennines close the view south).
The far rings are a skyline, not a survey (documented as such).
Decorative only (``SCENERY_``), about 2-3k triangles.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

import bpy

SCALES = (1.0, 1.15, 1.45, 1.9, 2.4, 2.55)
FRACTIONS = (0.0, 0.25, 0.65, 0.95, 1.0, 1.0)  # blend toward the regional profile
DIVISORS = (1, 3, 8, 16, 24, 24)
# The last ring is a closing ridge: never below the highest eye point on the road plus
# this margin, so no sky shows under the skyline from the top of the climb (in game the
# plain to the south and the lower east/west profile left blue gaps). Its farthest corner
# stays ~11 km from the road, inside the 15 km VR far plane.
CLOSING_MARGIN_M = 22.0


def _loop(mesh: bpy.types.Mesh) -> tuple[list[int], tuple[float, float, float, float]]:
    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    eps = 0.01
    edge = [v.index for v in mesh.vertices
            if abs(v.co.x - x0) < eps or abs(v.co.x - x1) < eps or abs(v.co.y - y0) < eps or abs(v.co.y - y1) < eps]
    w, h = x1 - x0, y1 - y0

    def perimeter(i: int) -> float:  # counter-clockwise from the south-west corner
        x, y = mesh.vertices[i].co.x, mesh.vertices[i].co.y
        if abs(y - y0) < eps:
            return x - x0
        if abs(x - x1) < eps:
            return w + (y - y0)
        if abs(y - y1) < eps:
            return w + h + (x1 - x)
        return 2 * w + h + (y1 - y)

    edge.sort(key=perimeter)
    return edge, (x0, y0, x1, y1)


def horizon_skirt(datum: float, background: Callable[[float, float], float | None],
                  material_name: str = "mat_backdrop_woodland") -> dict[str, Any]:
    terrain = bpy.data.objects["3GRASS_terrain"].data
    edge, (x0, y0, x1, y1) = _loop(terrain)
    if len(edge) < 16:
        return {"skipped": "terrain boundary not found"}
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    inner = [tuple(terrain.vertices[i].co) for i in edge]

    def regional(x: float, y: float, base: float) -> float:
        # absolute metres: plain ~45 m to the south, hills ~650 m to the north, ridge noise
        bearing = math.atan2(y - cy, x - cx)
        north = 0.5 + 0.5 * math.sin(bearing)
        ridge = 70 * math.sin(bearing * 5 + 1.3) + 40 * math.sin(bearing * 11 + 0.4)
        target = 45 + north ** 1.6 * 600 + ridge * north
        return 0.6 * target + 0.4 * base if north < 0.35 else target

    road = bpy.data.objects.get("1ROAD_main")
    eye_top = max(v.co.z for v in road.data.vertices) + 1.5 if road is not None else max(p[2] for p in inner)

    def closing(x: float, y: float) -> float:
        bearing = math.atan2(y - cy, x - cx)
        crest = 28 * math.sin(bearing * 7 + 0.6) + 17 * math.sin(bearing * 17 + 2.1) + 9 * math.sin(bearing * 31)
        return eye_top + CLOSING_MARGIN_M + 40 + crest  # crest >= -54: always above eye level

    rings: list[list[tuple[float, float, float]]] = [inner]
    last = len(SCALES) - 1
    for r, (scale, frac, div) in enumerate(zip(SCALES[1:], FRACTIONS[1:], DIVISORS[1:], strict=True), start=1):
        ring = []
        for k in range(0, len(inner), div):
            x, y, z = inner[k]
            px, py = cx + (x - cx) * scale, cy + (y - cy) * scale
            measured = background(px, py)
            if measured is not None:
                z_rel = measured - datum
            else:
                z_abs = z + datum
                z_rel = (1 - frac) * z_abs + frac * regional(px, py, z_abs) - datum
            if r == last:
                z_rel = max(z_rel, closing(px, py))
            ring.append((px, py, z_rel))
        rings.append(ring)

    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    starts = []
    for ring in rings:
        starts.append(len(verts))
        verts.extend(ring)
    for r in range(len(rings) - 1):
        a, b = rings[r], rings[r + 1]
        sa, sb = starts[r], starts[r + 1]
        i = j = 0
        na, nb = len(a), len(b)
        # zip the two closed loops by normalised parameter; faces point up (CCW seen from above)
        while i < na or j < nb:
            ta = (i + 1) / na if i < na else 2.0
            tb = (j + 1) / nb if j < nb else 2.0
            if ta <= tb:
                faces.append((sa + i % na, sa + (i + 1) % na, sb + j % nb))
                i += 1
            else:
                faces.append((sa + i % na, sb + (j + 1) % nb, sb + j % nb))
                j += 1
    mesh = bpy.data.meshes.new("SCENERY_horizon")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    up = sum(1 for p in mesh.polygons if p.normal.z > 0)
    if up < len(mesh.polygons) / 2:
        mesh.flip_normals()
    layer = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        for loop in poly.loop_indices:
            co = mesh.vertices[mesh.loops[loop].vertex_index].co
            layer.data[loop].uv = (co.x / 60, co.y / 60)
    mat = bpy.data.materials.get(material_name) or bpy.data.materials["mat_grass"]
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("SCENERY_horizon", mesh)
    bpy.context.scene.collection.objects.link(obj)
    return {"rings": len(rings), "triangles": len(faces), "outer_extent_m": round((x1 - x0) * SCALES[-1])}
