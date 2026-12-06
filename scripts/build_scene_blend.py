"""Build a procedural scene (demo ring or OSM road) as a real Blender scene.

    # demo ring
    blender --background --factory-startup --python scripts/build_scene_blend.py -- --save demo.blend
    # road from an OSM centerline (see docs/osm-import.md)
    blender --background --factory-startup --python scripts/build_scene_blend.py -- \
        --centerline my_road.centerline.json [--no-walls] [--verge 3] --save my_road.blend

The geometry is exactly the SceneSpec used by the pure-Python path, so the
two export paths can be compared. Textures are packed into the .blend and no
absolute path is stored.
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bootstrap import bootstrap, script_args  # noqa: E402

bootstrap()

import bpy  # noqa: E402

from ac_track_exporter.demo import demo_scene  # noqa: E402
from ac_track_exporter.scenespec import SceneSpec  # noqa: E402


def build_scene(spec: SceneSpec | None = None) -> None:
    """Replace the current file with an empty scene containing ``spec`` (default: demo)."""
    spec = spec if spec is not None else demo_scene()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    images = {}
    with tempfile.TemporaryDirectory() as tmp:
        for name, data in spec.textures.items():
            path = Path(tmp) / name
            path.write_bytes(data)
            img = bpy.data.images.load(str(path))
            img.name = name
            img.pack()
            img.filepath = ""  # packed only: no personal absolute path in the .blend
            images[name] = img

    materials = {}
    for mat_name, tex_name in spec.material_textures.items():
        mat = bpy.data.materials.new(mat_name)
        if bpy.app.version < (5, 0, 0):  # 5.x: always node-based, attribute deprecated
            mat.use_nodes = True
        tree = mat.node_tree
        bsdf = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
        tex = tree.nodes.new("ShaderNodeTexImage")
        tex.image = images[tex_name]
        tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        materials[mat_name] = mat

    for m in spec.meshes:
        mesh = bpy.data.meshes.new(m.name)
        mesh.from_pydata(m.positions, [], m.faces)
        uv = mesh.uv_layers.new(name="UVMap")
        li = 0
        for face_uv in m.face_uvs:
            for co in face_uv:
                uv.uv[li].vector = co
                li += 1
        mesh.materials.append(materials[m.material])
        mesh.validate()
        obj = bpy.data.objects.new(m.name, mesh)
        scene.collection.objects.link(obj)

    for h in spec.helpers:
        empty = bpy.data.objects.new(h.name, None)
        empty.empty_display_type = "SINGLE_ARROW" if h.name.startswith(("AC_TIME", "AC_AB_")) else "ARROWS"
        empty.empty_display_size = 2.0
        empty.location = h.location
        empty.rotation_euler = (0.0, 0.0, h.rotation_z)
        scene.collection.objects.link(empty)
    bpy.context.view_layer.update()


def main() -> None:
    parser = argparse.ArgumentParser(prog="build_scene_blend.py")
    parser.add_argument("--save", help="write the scene to this .blend file")
    parser.add_argument("--centerline", help="centerline JSON from `ac-track-exporter osm-centerline`")
    parser.add_argument("--verge", type=float, default=3.0, help="grass verge width (m)")
    parser.add_argument("--no-walls", action="store_true")
    args = parser.parse_args(script_args())

    spec = None
    if args.centerline:
        from ac_track_exporter.core.diagnostics import Report
        from ac_track_exporter.geo.centerline import Centerline
        from ac_track_exporter.geo.road_builder import RoadOptions, road_scene

        report = Report()
        spec = road_scene(
            Centerline.load(args.centerline),
            RoadOptions(verge_width_m=args.verge, walls=not args.no_walls),
            report,
        )
        print(report.format())
    build_scene(spec)
    if args.save:
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(args.save).resolve()))
        print(f"saved {args.save}")


if __name__ == "__main__":
    main()
