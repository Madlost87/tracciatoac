"""Blender UI layer (bpy-dependent). Registered via ac_track_exporter.register()."""

from __future__ import annotations

import bpy

from . import operators, panels, properties

_CLASSES = (*properties.CLASSES, *operators.CLASSES, *panels.CLASSES)


def register() -> None:
    for cls in _CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.ac_track = bpy.props.PointerProperty(type=properties.ACTX_TrackSettings)


def unregister() -> None:
    del bpy.types.Scene.ac_track
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)
