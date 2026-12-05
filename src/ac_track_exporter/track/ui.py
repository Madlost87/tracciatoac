"""ui/ui_track.json generation.

Field set taken from Kunos tracks as documented by the community and from
KinG-InFeT's generator (docs/track-folder-structure.md §ui). AC/CM read
string values for ``length``, ``width`` and ``pitboxes``; we follow that.
"""

from __future__ import annotations

import json

from ..core.model import TrackMetadata

GENERATOR_TAG = "ac_track_exporter"


def build_ui_track(meta: TrackMetadata) -> dict[str, object]:
    data: dict[str, object] = {
        "name": meta.name,
        "description": meta.description,
        "tags": list(meta.tags),
        "country": meta.country,
        "city": meta.city,
        "length": str(meta.length_m),
        "width": meta.width,
        "pitboxes": str(meta.pitboxes),
        "run": meta.run,
        "author": meta.author,
        "version": meta.version,
    }
    if meta.url:
        data["url"] = meta.url
    if meta.year is not None:
        data["year"] = meta.year
    return data


def render_ui_track_json(meta: TrackMetadata) -> str:
    return json.dumps(build_ui_track(meta), indent=2, ensure_ascii=False) + "\n"
