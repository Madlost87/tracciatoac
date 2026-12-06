"""ui/ui_track.json generation.

Field set taken from Kunos tracks as documented by the community and from
KinG-InFeT's generator (docs/track-folder-structure.md §ui). AC/CM read
string values for ``length``, ``width`` and ``pitboxes``; we follow that.
"""

from __future__ import annotations

import json

from ..core.model import TrackMetadata

GENERATOR_TAG = "ac_track_exporter"


def format_geotags(lat: float, lon: float) -> list[str]:
    """Kunos form, e.g. ``["45.486085 N", "11.082858 E"]`` (read by CSP for the sun position)."""
    return [f"{abs(lat):.6f} {'N' if lat >= 0 else 'S'}", f"{abs(lon):.6f} {'E' if lon >= 0 else 'W'}"]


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
    if meta.geotags is not None:
        data["geotags"] = format_geotags(*meta.geotags)
    return data


def render_ui_track_json(meta: TrackMetadata) -> str:
    return json.dumps(build_ui_track(meta), indent=2, ensure_ascii=False) + "\n"
