"""Panoramic horizon checks from several points of a built road (Blender, Workbench).

    blender --background <built .blend> --python scripts/render_horizon_check.py -- --prefix orizzonte
Writes <prefix>-<sample>-<heading>.png next to the .blend. The world is magenta so that
any gap in the scenery (sky visible below the skyline) stands out.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bootstrap import script_args  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--prefix", default="orizzonte")
    parser.add_argument("--samples", default="300,1500,2600,3600")
    args = parser.parse_args(script_args())
    out = Path(bpy.data.filepath).parent
    points = json.loads((out / "mizzole_castagne.centerline.json").read_text(encoding="utf8"))["points"]
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "TEXTURE"
    scene.display.shading.show_backface_culling = True  # like the game: holes show through
    if scene.world is None:
        scene.world = bpy.data.worlds.new("check")
    scene.world.color = (1.0, 0.0, 1.0)
    scene.display.shading.background_type = "WORLD"
    scene.render.resolution_x, scene.render.resolution_y = 1600, 500
    camera = bpy.data.objects.new("check_cam", bpy.data.cameras.new("check_cam"))
    camera.data.lens = 18
    camera.data.clip_end = 30000
    scene.collection.objects.link(camera)
    scene.camera = camera
    for sample in (int(s) for s in args.samples.split(",")):
        p = Vector(points[min(sample, len(points) - 1)]) + Vector((0, 0, 1.3))
        for heading in (0, 90, 180, 270):
            camera.location = p
            camera.rotation_euler = Euler((math.radians(88), 0, math.radians(heading)))
            scene.render.filepath = str(out / f"{args.prefix}-{sample}-{heading}.png")
            bpy.ops.render.render(write_still=True)
    print("HORIZON CHECK COMPLETE", flush=True)


if __name__ == "__main__":
    main()
