"""Render driver's-eye previews of the sample section (first ~500 m) of a built road.

Run inside Blender on a built .blend:
    blender --background build/.../actx_mizzole_castagne.blend --python-exit-code 2 \
        --python scripts/render_sample_section.py -- --prefix prima
Images are written next to the .blend as campione-<prefix>-<n>.png. They are Cycles
previews, not in-game screenshots.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bootstrap import script_args  # noqa: E402

# Centerline samples are 2 m apart: (sample, look-ahead samples, eye height, lens).
VIEWS = [(18, 22, 1.2, 24), (60, 20, 1.2, 24), (110, 20, 1.2, 24),
         (160, 20, 1.2, 24), (205, 20, 1.2, 24), (240, 18, 1.2, 24)]


def setup(scene: bpy.types.Scene, samples: int) -> bpy.types.Object:
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.transparent_max_bounces = 64  # stacked foliage cards
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.refresh_devices()
    gpu = False
    for device in prefs.devices:
        device.use = device.type == "CUDA"
        gpu = gpu or device.use
    scene.cycles.device = "GPU" if gpu else "CPU"
    scene.render.resolution_x, scene.render.resolution_y = 1200, 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    if scene.world is None:
        scene.world = bpy.data.worlds.new("Preview World")
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes["Background"]
    background.inputs["Color"].default_value = (0.62, 0.75, 1.0, 1.0)
    background.inputs["Strength"].default_value = 0.5
    light = bpy.data.lights.new("Preview Sun", "SUN")
    light.energy, light.angle = 2.5, math.radians(12)
    sun = bpy.data.objects.new("Preview Sun", light)
    scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(35), math.radians(-25), math.radians(-30))
    camera = bpy.data.objects.new("Preview Camera", bpy.data.cameras.new("Preview Camera"))
    scene.collection.objects.link(camera)
    camera.data.clip_end = 20000
    scene.camera = camera
    for material in bpy.data.materials:
        for node in material.node_tree.nodes if material.node_tree else ():
            if node.type == "BSDF_PRINCIPLED":
                node.inputs["Roughness"].default_value = 0.88
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    return camera


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--prefix", required=True)
    parser.add_argument("--samples", type=int, default=24)
    parser.add_argument("--at", default="", help="comma-separated centerline samples (whole-track views)")
    args = parser.parse_args(script_args())
    output = Path(bpy.data.filepath).parent
    points = json.loads((output / "mizzole_castagne.centerline.json").read_text(encoding="utf8"))["points"]
    scene = bpy.context.scene
    camera = setup(scene, args.samples)
    for obj in scene.objects:  # physics-only proxies are not rendered in game either
        obj.hide_render = obj.hide_render or obj.name.startswith("1WALL_proxy")
    views = [(int(s), 20, 1.2, 24) for s in args.at.split(",")] if args.at else VIEWS
    for n, (sample, ahead, eye, lens) in enumerate(views, 1):
        position = Vector(points[sample]) + Vector((0, 0, eye))
        target = Vector(points[sample + ahead]) + Vector((0, 0, eye * 0.8))
        camera.location = position
        camera.rotation_euler = (target - position).to_track_quat("-Z", "Y").to_euler()
        camera.data.lens = lens
        scene.render.filepath = str(output / f"campione-{args.prefix}-{sample if args.at else n}.png")
        bpy.ops.render.render(write_still=True)
    if args.at:
        print("SAMPLE RENDERS COMPLETE", flush=True)
        return
    # Aerial overview of the whole sample section.
    middle = Vector(points[125])
    camera.location = middle + Vector((-160, -140, 150))
    camera.rotation_euler = (middle - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.lens = 35
    scene.render.filepath = str(output / f"campione-{args.prefix}-aereo.png")
    bpy.ops.render.render(write_still=True)
    print("SAMPLE RENDERS COMPLETE", flush=True)


if __name__ == "__main__":
    main()
