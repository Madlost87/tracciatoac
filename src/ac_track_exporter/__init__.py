"""ac_track_exporter - Blender -> Assetto Corsa track exporter (KN5 + track folder).

The package is importable WITHOUT Blender: only :mod:`ac_track_exporter.addon`
imports ``bpy``, and only when :func:`register` is called by Blender.
See docs/architecture.md.
"""

__version__ = "0.1.0.dev0"

# Legacy add-on metadata (Blender also reads blender_manifest.toml for 4.2+
# extensions). Kept as a literal so Blender can parse it without importing.
bl_info = {
    "name": "AC Track Exporter (KN5)",
    "author": "ac_track_exporter contributors",
    "version": (0, 1, 0),
    "blender": (4, 2, 0),
    "location": "View3D > Sidebar > AC Track",
    "description": "Validate and export circuits to Assetto Corsa KN5 (experimental)",
    "category": "Import-Export",
}


def register() -> None:
    from .addon import register as _register

    _register()


def unregister() -> None:
    from .addon import unregister as _unregister

    _unregister()
