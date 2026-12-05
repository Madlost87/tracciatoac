"""Bake CC0 Poly Haven plant models into small transparent PNG impostors (X cards).

Run with Blender (no scene needed):
    blender --background --factory-startup --python-exit-code 2 \
        --python scripts/bake_vegetation_impostors.py -- --source <dir with polyhaven assets> --out assets/vegetation

Each job opens the source .blend, keeps only the chosen LOD0 objects, renders them
orthographically from the side on a transparent film, then thresholds alpha to 0/255
and bleeds leaf colour into transparent texels (no dark halos in mipmaps).
Source models: Poly Haven, CC0 1.0 (https://polyhaven.com/license).
"""

from __future__ import annotations

import argparse
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bootstrap import script_args  # noqa: E402


def open_asset(source: Path, asset: str) -> None:
    bpy.ops.wm.open_mainfile(filepath=str(source / asset / f"{asset}_1k.blend"))


def keep_only(names: list[str]) -> list[bpy.types.Object]:
    keep = []
    for obj in list(bpy.context.scene.objects):
        if obj.name in names:
            obj.hide_render = False
            keep.append(obj)
        else:
            obj.hide_render = True
    missing = set(names) - {o.name for o in keep}
    if missing:
        raise SystemExit(f"missing objects: {sorted(missing)}")
    return keep


def duplicate(obj: bpy.types.Object, location: Vector, scale: float, spin: float) -> bpy.types.Object:
    copy = obj.copy()
    copy.location = location
    copy.scale = (scale, scale, scale)
    copy.rotation_euler = (0, 0, spin)
    copy.hide_render = False
    bpy.context.scene.collection.objects.link(copy)
    return copy


def stage(scene: bpy.types.Scene, samples: int) -> bpy.types.Object:
    scene.render.engine = "CYCLES"
    scene.render.use_stamp_filename = False  # no local .blend path in the PNG metadata
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.cycles.device = "CPU"
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    world = bpy.data.worlds.new("bake")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.62, 0.68, 0.75, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.75
    scene.world = world
    for obj in list(scene.objects):
        if obj.type in {"LIGHT", "CAMERA"}:
            obj.hide_render = True
    sun = bpy.data.objects.new("bake_sun", bpy.data.lights.new("bake_sun", "SUN"))
    sun.data.energy = 2.6
    sun.data.angle = math.radians(20)
    sun.rotation_euler = (math.radians(48), 0, math.radians(28))  # from the camera side, above
    scene.collection.objects.link(sun)
    camera = bpy.data.objects.new("bake_cam", bpy.data.cameras.new("bake_cam"))
    camera.data.type = "ORTHO"
    camera.rotation_euler = (math.radians(90), 0, 0)  # looks along +Y
    scene.collection.objects.link(camera)
    scene.camera = camera
    return camera


def bounds(objs: list[bpy.types.Object]) -> tuple[Vector, Vector]:
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def render(objs: list[bpy.types.Object], width: int, height: int, path: Path, samples: int = 48) -> None:
    """Frame the objects with the ground line at the bottom edge of the image."""
    scene = bpy.context.scene
    camera = stage(scene, samples)
    lo, hi = bounds(objs)
    size_x, size_z = (hi.x - lo.x) * 1.04, (hi.z - lo.z) * 1.03
    aspect = width / height
    ortho = max(size_x, size_z * aspect)
    scene.render.resolution_x, scene.render.resolution_y = width, height
    camera.data.ortho_scale = ortho
    camera.location = (((lo.x + hi.x) / 2), lo.y - 50, lo.z + ortho / aspect / 2 - 0.002 * ortho)
    camera.data.clip_end = 200
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def finish(raw: Path, out: Path, tint: tuple[float, float, float] = (1, 1, 1)) -> np.ndarray:
    """Binary alpha, colour bleed into transparent texels, optional tint; returns HxWx4 (top row first)."""
    image = bpy.data.images.load(str(raw))
    w, h = image.size
    px = np.array(image.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1].copy()
    bpy.data.images.remove(image)
    mask = px[..., 3] > 0.5
    rgb = px[..., :3] * np.array(tint, dtype=np.float32)
    filled = mask.copy()
    for _ in range(12):  # dilate colour outward a few texels
        acc = np.zeros_like(rgb)
        cnt = np.zeros(mask.shape, dtype=np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            src = np.roll(filled, (dy, dx), axis=(0, 1))
            acc += np.roll(rgb, (dy, dx), axis=(0, 1)) * src[..., None]
            cnt += src
        grow = (~filled) & (cnt > 0)
        rgb[grow] = acc[grow] / cnt[grow][:, None]
        filled |= grow
    if mask.any():
        rgb[~filled] = rgb[mask].mean(axis=0)
    out_px = np.concatenate([np.clip(rgb, 0, 1), mask[..., None].astype(np.float32)], axis=2)
    save(out_px, out)
    return out_px


def save(px: np.ndarray, path: Path) -> None:
    h, w, _ = px.shape
    image = bpy.data.images.new(path.stem, width=w, height=h, alpha=True)
    image.pixels.foreach_set(px[::-1].ravel())
    image.filepath_raw = str(path)
    image.file_format = "PNG"
    image.save()
    bpy.data.images.remove(image)


def meadow_tile(source: Path, out: Path, rng: random.Random, tile_m: float = 4.0, size: int = 512) -> None:
    """Top-down, seamlessly tiling meadow (``tile_m`` metres per repeat) from CC0 grass clumps."""
    open_asset(source, "grass_medium_01")
    names = [o.name for o in bpy.context.scene.objects if o.name.startswith("grass_medium_01_")
             and o.name.endswith("_LOD0") and "geonodes" not in o.name]
    protos = keep_only(names)
    for p in protos:
        p.hide_render = True
    scene = bpy.context.scene
    camera = stage(scene, 40)
    scene.render.film_transparent = False
    soil = bpy.data.materials.new("soil")
    soil.use_nodes = True
    soil.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.09, 0.08, 0.035, 1)
    soil.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1.0
    bpy.ops.mesh.primitive_plane_add(size=tile_m * 3, location=(0, 0, -0.01))
    bpy.context.object.data.materials.append(soil)
    for _ in range(2600):
        x, y = rng.uniform(0, tile_m), rng.uniform(0, tile_m)
        proto, scale, spin = rng.choice(protos), rng.uniform(1.3, 2.3), rng.uniform(0, math.tau)
        for dx in (-tile_m, 0, tile_m):  # wrapped copies make the tile seamless
            for dy in (-tile_m, 0, tile_m):
                if -0.4 < x + dx < tile_m + 0.4 and -0.4 < y + dy < tile_m + 0.4:
                    duplicate(proto, Vector((x + dx - tile_m / 2, y + dy - tile_m / 2, 0)), scale, spin)
    camera.rotation_euler = (0, 0, 0)  # straight down
    camera.location = (0, 0, 20)
    camera.data.ortho_scale = tile_m
    camera.data.clip_end = 60
    scene.render.resolution_x = scene.render.resolution_y = size
    sun = bpy.data.objects["bake_sun"]
    sun.rotation_euler = (math.radians(35), 0, math.radians(40))
    scene.render.filepath = str(out / "_raw" / "meadow.png")
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(scene.render.filepath)
    px = np.array(image.pixels[:], dtype=np.float32).reshape(size, size, 4)[::-1].copy()
    px[..., :3] *= np.array((1.22, 1.30, 0.98), dtype=np.float32)  # May greens
    px[..., 3] = 1.0
    save(np.clip(px, 0, 1), out / "meadow_tile.png")


def olives(source: Path, out: Path) -> None:
    """Olive trees: squat, wide CC0 island trees, foliage turned silver grey-green.

    Square 512 px images; the tree fills the width, the ground line is the bottom edge.
    """
    raw = out / "_raw"
    jobs = (("island_tree_02", 0.0), ("island_tree_03", 0.0), ("island_tree_02", 2.4))
    for n, (asset, spin) in enumerate(jobs):
        open_asset(source, asset)
        (tree,) = keep_only([f"{asset}_LOD0"])
        tree.rotation_euler = (0, 0, spin)
        render([tree], 512, 512, raw / f"olive_{n}.png", samples=48)
        px = finish(raw / f"olive_{n}.png", raw / f"olive_{n}_f.png")
        rgb = px[..., :3]
        lum = rgb.mean(axis=2, keepdims=True)
        # olive leaves: dull green on top, silvery underside -> low saturation, a cool grey cast
        leaves = rgb[..., 1:2] > rgb[..., 0:1] * 0.95
        # the side-lit bake comes out darker than olives read in daylight: lift the canopy
        silver = lum * np.array((0.92, 1.0, 0.90), np.float32) * 1.55 + 0.05
        olive = np.where(leaves, rgb * 0.55 + silver * 0.45, rgb * 1.2) * 1.25
        save(np.concatenate([np.clip(olive, 0, 1), px[..., 3:]], axis=2), out / f"olive_{n}.png")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--only", choices=("all", "meadow", "olive"), default="all")
    args = parser.parse_args(script_args())
    source, out = Path(args.source).resolve(), Path(args.out).resolve()
    raw = out / "_raw"
    raw.mkdir(parents=True, exist_ok=True)
    rng = random.Random(1204)
    spring = (0.98, 1.06, 0.86)  # Street View in May: lighter, yellower greens
    if args.only in ("all", "olive"):
        olives(source, out)
    if args.only == "olive":
        print("IMPOSTORS COMPLETE", flush=True)
        return
    meadow_tile(source, out, random.Random(4040))
    if args.only == "meadow":
        print("IMPOSTORS COMPLETE", flush=True)
        return

    # Broadleaf tree from three azimuths: three distinct silhouettes from one CC0 model.
    for n, spin in enumerate((0.0, 2.1, 4.2)):
        open_asset(source, "tree_small_02")
        (tree,) = keep_only(["tree_small_02_LOD0"])
        tree.rotation_euler = (0, 0, spin)
        render([tree], 512, 512, raw / f"tree_{n}.png")
        finish(raw / f"tree_{n}.png", out / f"tree_broadleaf_{n}.png", spring)

    def protos_of(asset: str) -> list[bpy.types.Object]:
        open_asset(source, asset)
        names = [o.name for o in bpy.context.scene.objects if o.name.startswith(asset + "_")
                 and o.name.endswith("_LOD0") and "geonodes" not in o.name and "tiny" not in o.name]
        protos = keep_only(names)
        for p in protos:
            p.hide_render = True
        return protos

    # Four dense leafy bushes (scrub, hedge bases) in a 2x2 atlas of 256 px cells,
    # each a cluster of the CC0 shrub_01 plants.
    cells = []
    for cell in range(4):
        protos = protos_of("shrub_01")
        cluster = []
        for _ in range(14 + 3 * cell):
            a, d = rng.uniform(0, math.tau), 0.35 * math.sqrt(rng.random())
            proto = rng.choice(protos)
            cluster.append(duplicate(proto, Vector((math.cos(a) * d, math.sin(a) * d * 0.6, 0)),
                                     rng.uniform(1.6, 2.6), rng.uniform(0, math.tau)))
        render(cluster, 256, 256, raw / f"bush_{cell}.png", samples=40)
        cells.append(finish(raw / f"bush_{cell}.png", raw / f"bush_{cell}_f.png", spring))
    atlas = np.concatenate([np.concatenate(cells[:2], axis=1), np.concatenate(cells[2:], axis=1)], axis=0)
    save(atlas, out / "bushes_atlas.png")

    # Verge atlas: a 2.4 m strip of tall meadow grass (top) and sparse wild weeds (bottom).
    protos = protos_of("grass_medium_01")
    strip = []
    for i in range(90):
        proto = rng.choice(protos)
        x = -1.2 + 2.4 * (i + rng.random()) / 90
        clump = duplicate(proto, Vector((x, rng.uniform(-0.15, 0.15), 0)), rng.uniform(1.6, 2.2),
                          rng.uniform(0, math.tau))
        clump.scale.z *= rng.uniform(1.3, 1.9)  # roadside grass in May is tall and seeding
        strip.append(clump)
    render(strip, 512, 256, raw / "grass.png", samples=32)
    grass = finish(raw / "grass.png", raw / "grass_f.png", (1.22, 1.28, 0.98))

    protos = protos_of("shrub_02")
    weeds = [duplicate(p, Vector((-1.8 + 1.2 * k, 0, 0)), 1.0, rng.uniform(0, math.tau))
             for k, p in enumerate(protos)]
    render(weeds, 512, 256, raw / "weeds.png", samples=32)
    flowers = finish(raw / "weeds.png", raw / "weeds_f.png", spring)
    save(np.concatenate([grass, flowers], axis=0), out / "verge_atlas.png")
    print("IMPOSTORS COMPLETE", flush=True)


if __name__ == "__main__":
    main()
