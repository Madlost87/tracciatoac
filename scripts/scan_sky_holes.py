"""Find every place where the sky would show *through* the scenery in AC (blue holes).

    blender --background <built .blend> --python scripts/scan_sky_holes.py -- [--step 10]

Ray casting from the driver's eye (1.2 m above the centreline, every ``step`` samples)
in all directions at or below the horizontal. The horizon skirt closes above eye level
all around, so each of these rays must end on a front face of opaque scenery. A ray
that escapes, or reaches the sky only through faces seen from behind (AC culls back
faces), is a hole. Cutout cards (trees, grass), wires and the invisible collision
proxies are left out: they never close the view. Writes ``sky-holes.json`` with each
hole and the object whose missing or reversed faces cause it.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bootstrap import script_args  # noqa: E402

SKIP_PREFIXES = ("1WALL_proxy", "SCENERY_wire", "SCENERY_sample_wires", "SCENERY_impostor", "SCENERY_valley_woodland")


def opaque(obj: bpy.types.Object) -> bool:
    if obj.type != "MESH" or obj.hide_render or obj.name.startswith(SKIP_PREFIXES):
        return False
    names = [m.name for m in obj.data.materials if m is not None]
    return not any(n.startswith(("mat_cutout_", "mat_tree_cutout_")) or n == "mat_vine" or "wire" in n
                   for n in names)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--step", type=int, default=10)
    parser.add_argument("--azimuths", type=int, default=360)
    args = parser.parse_args(script_args())
    blend_dir = Path(bpy.data.filepath).parent
    points = json.loads((blend_dir / "mizzole_castagne.centerline.json").read_text(encoding="utf8"))["points"]
    verts: list[Vector] = []
    faces: list[tuple[int, ...]] = []
    owner: list[str] = []
    for obj in bpy.context.scene.objects:
        if not opaque(obj):
            continue
        m = obj.matrix_world
        base = len(verts)
        verts.extend(m @ v.co for v in obj.data.vertices)
        for p in obj.data.polygons:
            vs = list(p.vertices)
            for k in range(1, len(vs) - 1):  # triangulate: one owner entry per triangle
                faces.append((base + vs[0], base + vs[k], base + vs[k + 1]))
                owner.append(obj.name)
    bvh = BVHTree.FromPolygons(verts, faces, all_triangles=True)
    print(f"BVH: {len(faces)} opaque triangles", flush=True)
    # Below the horizontal every ray must end on scenery. Above it the sky is fine, unless
    # the ray first crossed an object from behind (a house or wall with a culled face).
    elevations = [-0.2, -0.6, -1.2, -2, -3, -4.5, -6, -8, -11, -15, -20, -28, 1, 3, 6, 10, 15, 22, 32, 45]
    holes = []
    by_object: Counter[str] = Counter()
    by_place: dict[int, int] = defaultdict(int)
    for sample in range(0, len(points), args.step):
        eye = Vector(points[sample]) + Vector((0, 0, 1.2))
        for a in range(args.azimuths):
            az = math.tau * a / args.azimuths
            for el in elevations:
                e = math.radians(el)
                d = Vector((math.cos(az) * math.cos(e), math.sin(az) * math.cos(e), math.sin(e)))
                origin = eye.copy()
                culprit = None
                travelled = 0.0
                for _ in range(8):  # pass through back faces, as AC's culling would
                    loc, normal, index, dist = bvh.ray_cast(origin, d, 20000.0 - travelled)
                    if loc is None:
                        break
                    travelled += dist
                    if normal.dot(d) < 0:
                        culprit = "closed"
                        break
                    culprit = owner[index]  # seen from behind: invisible in AC
                    origin = loc + d * 0.01
                if culprit == "closed" or (culprit is None and el > 0):
                    continue
                culprit = culprit or "nothing (gap)"
                holes.append({"sample": sample, "arc_m": sample * 2, "azimuth_deg": round(math.degrees(az)),
                              "elevation_deg": el, "through": culprit, "after_m": round(travelled, 1)})
                by_object[culprit] += 1
                by_place[sample] += 1
        if sample % 200 == 0:
            print(f"sample {sample}/{len(points)}: {len(holes)} hole rays so far", flush=True)
    (blend_dir / "sky-holes.json").write_text(json.dumps(holes, indent=0), encoding="utf8")
    print("HOLE RAYS BY CAUSE:", by_object.most_common(25), flush=True)
    print("WORST PLACES (sample: rays):", sorted(by_place.items(), key=lambda kv: -kv[1])[:25], flush=True)
    print(f"SCAN COMPLETE: {len(holes)} hole rays", flush=True)


if __name__ == "__main__":
    main()
