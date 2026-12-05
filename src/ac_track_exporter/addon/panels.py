"""Sidebar panel: View3D > Sidebar (N) > AC Track."""

from __future__ import annotations

from typing import Any

import bpy

from .operators import LAST_REPORT


class ACTX_PT_main(bpy.types.Panel):
    bl_label = "AC Track Exporter"
    bl_idname = "ACTX_PT_main"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "AC Track"

    def draw(self, context: Any) -> None:
        s = context.scene.ac_track
        col = self.layout.column()
        col.label(text="Experimental: not verified in-game yet", icon="ERROR")
        col.prop(s, "config_path")
        sub = col.column()
        sub.enabled = not s.config_path
        for name in ("slug", "track_name", "author", "description", "pitboxes"):
            sub.prop(s, name)
        col.separator()
        col.prop(s, "output_dir")
        col.prop(s, "replace_output")
        col.operator("ac_track.validate", icon="CHECKMARK")
        col.operator("ac_track.export", icon="EXPORT")
        col.separator()
        col.prop(s, "tracks_dir")
        col.prop(s, "backup_dir")
        col.operator("ac_track.install", icon="PLAY")
        if LAST_REPORT["text"]:
            col.separator()
            col.label(text=f"Last check: {LAST_REPORT['errors']} errors, {LAST_REPORT['warnings']} warnings")


CLASSES = (ACTX_PT_main,)
