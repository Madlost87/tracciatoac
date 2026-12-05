"""Configure a generated example for the dedicated local Windows environment."""

import json
import sys
from pathlib import Path

import bpy


def main() -> None:
    repo = Path(__file__).resolve().parents[1]
    settings = json.loads((repo / "windows.local.json").read_text(encoding="utf-8-sig"))
    slug = sys.argv[sys.argv.index("--") + 1]
    scene = bpy.context.scene
    s = scene.ac_track
    s.slug = slug
    s.track_name = "ACTX Demo Ring" if slug == "actx_demo_ring" else "ACTX Synthetic Road"
    s.author = "ac_track_exporter contributors"
    s.description = "Procedural example reconstructed on Windows; in-game verification pending."
    s.output_dir = str(repo / "build")
    s.tracks_dir = settings["tracks_dir"]
    s.backup_dir = str(repo / "ac_backups")
    s.replace_output = True
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    positions = [obj.matrix_world @ vertex.co for obj in scene.objects
                 if obj.type == "MESH" for vertex in obj.data.vertices]
    mins = [min(v[i] for v in positions) for i in range(3)]
    maxs = [max(v[i] for v in positions) for i in range(3)]
    center = tuple((a + b) / 2 for a, b in zip(mins, maxs, strict=True))
    extent = max(b - a for a, b in zip(mins, maxs, strict=True))
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.show_region_ui = True
                space.region_3d.view_location = center
                space.region_3d.view_distance = extent * 1.5
    bpy.context.preferences.view.show_splash = False
    bpy.ops.wm.save_userpref()
    assert bpy.ops.ac_track.validate() == {"FINISHED"}
    bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
    print("Configured scene and verified installed extension:", slug)


if __name__ == "__main__":
    main()
