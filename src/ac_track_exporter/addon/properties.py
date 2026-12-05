"""Scene-level settings shown in the UI. Mirrors a subset of ac_track.json
(docs/decisions/0010-configuration.md). When ``config_path`` is set, the JSON
file wins over these fields."""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty, IntProperty, StringProperty


class ACTX_TrackSettings(bpy.types.PropertyGroup):
    slug: StringProperty(name="Slug", description="Folder/KN5 name: a-z, 0-9, _", default="my_track")
    track_name: StringProperty(name="Name", default="My Track")
    author: StringProperty(name="Author", default="")
    description: StringProperty(name="Description", default="")
    pitboxes: IntProperty(name="Pit boxes", min=1, max=128, default=1)
    config_path: StringProperty(
        name="Config JSON", subtype="FILE_PATH", default="",
        description="Optional ac_track.json; overrides the fields above",
    )
    output_dir: StringProperty(
        name="Output folder", subtype="DIR_PATH", default="//ac_export",
        description="Where the track folder is built (not the game folder)",
    )
    replace_output: BoolProperty(
        name="Replace previous build", default=True,
        description="Rebuild the output folder if it was produced by this add-on",
    )
    tracks_dir: StringProperty(
        name="AC content/tracks", subtype="DIR_PATH", default="",
        description="<Assetto Corsa>/content/tracks (stored in the .blend: do not commit personal paths)",
    )
    backup_dir: StringProperty(
        name="Backup folder", subtype="DIR_PATH", default="//ac_backups",
        description="Previous installs are moved here (must be outside content/tracks)",
    )


CLASSES = (ACTX_TrackSettings,)
