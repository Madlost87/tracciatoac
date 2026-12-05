"""Driver's-eye views rendered from the geometry *read back from the KN5*.

The KN5 is parsed with the project's reader (``kn5.reader``), every renderable mesh is
rebuilt with its UVs and embedded textures, and EEVEE renders the views. What you see is
what the game receives, not the Blender scene: this is how the "blue holes" bug (tangents
written as UVs) was found, and how fences, signs and markings were checked.

Run inside Blender on the built .blend (only its centreline JSON and file path are used;
its own meshes are hidden):

    blender --background build/<track>/campione/<slug>.blend --python-exit-code 2 \
        --python scripts/render_kn5_views.py -- --kn5 <package>/<slug>.kn5 --out <dir> \
        [--fov 75] [--sample 400 2560:30 ...] [--aim 6940:-5 1122:0:18 ...]

``--sample N[:yaw]``  camera on centreline sample N (samples are ~2 m apart), looking
                      along the road, optionally turned ``yaw`` degrees (left positive).
``--aim S:L[:B]``     camera B m (default 22) before station S m, aimed at the point L m
                      left of the centre (negative = right) at station S, 1 m up.
Images: ``view-<N>-<yaw>.png`` and ``aim-<S>.png``. Collision proxies (``1WALL*``) and
non-renderable nodes are skipped; alpha-tested materials are dithered.
"""

from __future__ import annotations

import argparse
import bisect
import json
import math
import struct
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bootstrap import bootstrap, script_args  # noqa: E402

bootstrap()
from ac_track_exporter.kn5.reader import parse_kn5_file  # noqa: E402

# KN5 (AC: Y up) -> Blender (Z up)
AC_TO_BLENDER = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def extract_textures(data: bytes, folder: Path) -> dict[str, bpy.types.Image]:
    """Write the embedded textures to ``folder`` and load them."""
    folder.mkdir(parents=True, exist_ok=True)
    pos = 6
    version = struct.unpack_from("<i", data, pos)[0]
    pos += 4 + (4 if version > 5 else 0)
    count = struct.unpack_from("<i", data, pos)[0]
    pos += 4
    images = {}
    for _ in range(count):
        pos += 4
        n = struct.unpack_from("<i", data, pos)[0]
        pos += 4
        name = data[pos:pos + n].decode("utf-8")
        pos += n
        size = struct.unpack_from("<i", data, pos)[0]
        pos += 4
        path = folder / name
        path.write_bytes(data[pos:pos + size])
        pos += size
        images[name] = bpy.data.images.load(str(path))
    return images


def build_materials(doc, images) -> list[bpy.types.Material]:
    mats = []
    for km in doc.materials:
        m = bpy.data.materials.new("kn5_" + km.name)
        m.use_nodes = True
        m.use_backface_culling = True  # AC culls back faces too
        nt = m.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        bsdf.inputs["Roughness"].default_value = 0.9
        tex = next((t for slot, _, t in km.textures if slot == "txDiffuse"), None)
        if tex in images:
            node = nt.nodes.new("ShaderNodeTexImage")
            node.image = images[tex]
            nt.links.new(node.outputs["Color"], bsdf.inputs["Base Color"])
            if km.alpha_tested:
                nt.links.new(node.outputs["Alpha"], bsdf.inputs["Alpha"])
                m.surface_render_method = "DITHERED"
        mats.append(m)
    return mats


def build_meshes(node, parent: Matrix, mats, scene) -> None:
    m = parent
    if node.node_class == 1 and getattr(node, "matrix", None):
        m = parent @ Matrix([node.matrix[0:4], node.matrix[4:8], node.matrix[8:12], node.matrix[12:16]]).transposed()
    if getattr(node, "positions", None) and node.renderable and not node.name.startswith("1WALL"):
        stride = len(node.vertex_floats) // len(node.positions)
        vf = node.vertex_floats
        verts = [tuple(AC_TO_BLENDER @ (m @ Vector((*p, 1.0))))[:3] for p in node.positions]
        me = bpy.data.meshes.new("k_" + node.name)
        me.from_pydata(verts, [], [tuple(node.indices[k:k + 3]) for k in range(0, len(node.indices), 3)])
        uvl = me.uv_layers.new(name="UV")
        for poly in me.polygons:
            for li in poly.loop_indices:
                v = me.loops[li].vertex_index
                uvl.data[li].uv = (vf[v * stride + 6], 1.0 - vf[v * stride + 7])
        me.materials.append(mats[node.material_index])
        me.shade_smooth()
        ob = bpy.data.objects.new("k_" + node.name, me)
        scene.collection.objects.link(ob)
    for child in node.children:
        build_meshes(child, m, mats, scene)


def setup_scene(scene, fov: float, width: int, height: int):
    for o in list(scene.objects):
        if o.type == "MESH":
            o.hide_render = True
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.use_stamp_filename = False  # no local .blend path in the PNG metadata
    scene.eevee.taa_render_samples = 16
    world = scene.world or bpy.data.worlds.new("kn5_views")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.45, 0.62, 0.85, 1)
    bg.inputs[1].default_value = 1.0
    sun = bpy.data.objects.new("kn5_views_sun", bpy.data.lights.new("kn5_views_sun", "SUN"))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(50), 0, math.radians(30))
    scene.collection.objects.link(sun)
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.view_settings.view_transform = "Standard"
    cam = bpy.data.objects.new("kn5_views_cam", bpy.data.cameras.new("kn5_views_cam"))
    cam.data.lens_unit = "FOV"
    cam.data.angle = math.radians(fov)
    cam.data.clip_start, cam.data.clip_end = 0.05, 15000
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--kn5", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--fov", type=float, default=75.0)
    parser.add_argument("--width", type=int, default=1600)
    parser.add_argument("--height", type=int, default=900)
    parser.add_argument("--sample", nargs="*", default=[], help="N[:yaw_deg]")
    parser.add_argument("--aim", nargs="*", default=[], help="station:lateral[:back]")
    parser.add_argument("--centerline", help="default: the *.centerline.json next to the .blend")
    args = parser.parse_args(script_args())

    kn5, out = Path(args.kn5), Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    if args.centerline:
        centerline = Path(args.centerline)
    else:
        centerline = next(Path(bpy.data.filepath).parent.glob("*.centerline.json"))
    points = [Vector(p) for p in json.loads(centerline.read_text(encoding="utf-8"))["points"]]
    arc = [0.0]
    for a, b in zip(points, points[1:], strict=False):
        arc.append(arc[-1] + (a.xy - b.xy).length)

    scene = bpy.context.scene
    cam = setup_scene(scene, args.fov, args.width, args.height)
    images = extract_textures(kn5.read_bytes(), out / "kn5tex")
    doc = parse_kn5_file(kn5, keep_geometry=True)
    build_meshes(doc.root, Matrix.Identity(4), build_materials(doc, images), scene)

    def at(s: float) -> tuple[Vector, Vector]:
        k = max(0, min(len(arc) - 2, bisect.bisect_right(arc, s) - 1))
        t = (s - arc[k]) / max(1e-6, arc[k + 1] - arc[k])
        d = (points[k + 1] - points[k]).normalized()
        return points[k].lerp(points[k + 1], t), Vector((-d.y, d.x, 0)).normalized()

    def shoot(location: Vector, target_dir: Vector, name: str) -> None:
        cam.location = location
        cam.rotation_euler = target_dir.to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(out / name)
        bpy.ops.render.render(write_still=True)
        print("SHOT", scene.render.filepath, flush=True)

    for spec in args.sample:
        parts = spec.split(":")
        i = int(parts[0])
        yaw = math.radians(float(parts[1])) if len(parts) > 1 else 0.0
        fwd = (points[min(i + 4, len(points) - 1)] - points[i]).normalized()
        c, s = math.cos(yaw), math.sin(yaw)
        fwd = Vector((fwd.x * c - fwd.y * s, fwd.x * s + fwd.y * c, 0.04))
        right = Vector((fwd.y, -fwd.x, 0)).normalized()
        shoot(points[i] - right * 0.35 + Vector((0, 0, 1.05)), fwd, f"view-{i}-{parts[1] if len(parts) > 1 else 0}.png")

    for spec in args.aim:
        parts = [float(x) for x in spec.split(":")]
        s, lateral = parts[0], parts[1]
        back = parts[2] if len(parts) > 2 else 22.0
        eye, left = at(s - back)
        target, target_left = at(s)
        location = eye + left * 0.35 + Vector((0, 0, 1.05))
        shoot(location, target + target_left * lateral + Vector((0, 0, 1.0)) - location, f"aim-{int(s)}.png")


if __name__ == "__main__":
    main()
