"""Track package builder: writes an installable track folder (not yet installed).

Layout produced (docs/track-folder-structure.md)::

    <out>/<slug>/
        <slug>.kn5
        data/surfaces.ini
        ui/ui_track.json
        ui/preview.png        (placeholder)
        ui/outline.png        (generated from road footprint)
        map.png               (generated from road footprint)
        data/map.ini          (aligns map.png with the world, see render_map_ini)
        ac_track_exporter.json  (manifest: generator, file hashes)

No models.ini: a single-layout track with ``<slug>.kn5`` does not need one
(KinG-InFeT, community docs). No ai/ folder: AI lines are recorded in-game
(docs/track-folder-structure.md §ai).
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from .. import __version__
from ..core.model import Kn5Document, MeshNode, TrackMetadata, Vec3
from ..kn5.writer import write_kn5
from . import images
from .surfaces import SurfaceDef, parse_physics_name, render_surfaces_ini, surfaces_for_keys
from .ui import render_ui_track_json

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_]{0,62}$")
MANIFEST_NAME = "ac_track_exporter.json"


def is_valid_slug(slug: str) -> bool:
    return bool(SLUG_RE.match(slug))


@dataclass
class PackageResult:
    root: Path
    files: dict[str, str] = field(default_factory=dict)  # relative path -> sha256
    placeholders: list[str] = field(default_factory=list)


Triangle = tuple[Vec3, Vec3, Vec3]


def _road_triangles(doc: Kn5Document) -> list[Triangle]:
    tris: list[Triangle] = []
    for node in doc.mesh_nodes():
        phys = parse_physics_name(node.name)
        if phys is None or phys.key not in ("ROAD", "KERB", "PIT"):
            continue
        tris.extend(_node_triangles(node))
    return tris


def _node_triangles(node: MeshNode) -> list[Triangle]:
    p = [v.position for v in node.vertices]
    i = node.indices
    return [(p[i[k]], p[i[k + 1]], p[i[k + 2]]) for k in range(0, len(i), 3)]


MAP_SIZE_PX = 1024
MAP_MARGIN_PX = 20
MAP_STROKE_PX = 2


def render_map_ini(road: list[Triangle]) -> str:
    """``data/map.ini`` for ``map.png``: pixel = (world X/Z + OFFSET) / SCALE_FACTOR.

    Same keys and meaning as the maps of Kunos and of the hill-climb mods
    (WIDTH/HEIGHT = image size in pixels, SCALE_FACTOR = metres per pixel).
    """
    min_x, min_z, scale, w, h = images.top_down_frame(road, MAP_SIZE_PX, MAP_MARGIN_PX)
    metres = 1.0 / scale
    return (
        "[PARAMETERS]\n"
        f"WIDTH={w}\n"
        f"HEIGHT={h}\n"
        f"MARGIN={MAP_MARGIN_PX}\n"
        f"SCALE_FACTOR={metres:.6f}\n"
        f"MAX_SIZE={MAP_SIZE_PX}\n"
        f"X_OFFSET={MAP_MARGIN_PX * metres - min_x:.3f}\n"
        f"Z_OFFSET={MAP_MARGIN_PX * metres - min_z:.3f}\n"
        "DRAWING_SIZE=10\n"
    )


def used_surface_keys(doc: Kn5Document) -> set[str]:
    keys = set()
    for node in doc.mesh_nodes():
        phys = parse_physics_name(node.name)
        if phys is not None:
            keys.add(phys.key)
    return keys


def build_files(
    doc: Kn5Document,
    meta: TrackMetadata,
    custom_surfaces: dict[str, SurfaceDef] | None = None,
) -> tuple[dict[str, bytes], list[str]]:
    """All package files in memory: ``{relative_posix_path: bytes}`` and placeholder list."""
    if not is_valid_slug(meta.slug):
        raise ValueError(f"invalid slug '{meta.slug}' (allowed: {SLUG_RE.pattern})")
    files: dict[str, bytes] = {}
    files[f"{meta.slug}.kn5"] = write_kn5(doc)
    surfaces = surfaces_for_keys(used_surface_keys(doc), custom_surfaces)
    files["data/surfaces.ini"] = render_surfaces_ini(surfaces).encode("utf-8")
    files["ui/ui_track.json"] = render_ui_track_json(meta).encode("utf-8")

    road = _road_triangles(doc)
    w, h, px = images.rasterize_top_down(road, 512, (255, 255, 255, 255), (0, 0, 0, 0))
    files["ui/outline.png"] = images.encode_png_rgba(w, h, px, images.PLACEHOLDER_COMMENT)
    w, h, px = images.rasterize_top_down(
        road, MAP_SIZE_PX, (255, 255, 255, 255), (0, 0, 0, 0), MAP_MARGIN_PX, MAP_STROKE_PX
    )
    files["map.png"] = images.encode_png_rgba(w, h, px, images.PLACEHOLDER_COMMENT)
    if road:
        files["data/map.ini"] = render_map_ini(road).encode("utf-8")
    w, h, px = images.rasterize_top_down(road, 355, (220, 220, 220, 255), (40, 70, 40, 255))
    files["ui/preview.png"] = images.encode_png_rgba(w, h, px, images.PLACEHOLDER_COMMENT)
    placeholders = ["ui/preview.png", "ui/outline.png", "map.png"]

    manifest = {
        "generator": "ac_track_exporter",
        "generator_version": __version__,
        "slug": meta.slug,
        "kn5_version": doc.version,
        "placeholders": placeholders,
        "files": {k: hashlib.sha256(v).hexdigest() for k, v in sorted(files.items())},
    }
    files[MANIFEST_NAME] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")
    return files, placeholders


def write_package(
    doc: Kn5Document,
    meta: TrackMetadata,
    out_dir: str | Path,
    custom_surfaces: dict[str, SurfaceDef] | None = None,
    replace: bool = False,
) -> PackageResult:
    """Write ``<out_dir>/<slug>/``. Refuses to touch an existing folder unless
    ``replace`` is set AND that folder carries our manifest."""
    files, placeholders = build_files(doc, meta, custom_surfaces)
    root = Path(out_dir) / meta.slug
    if root.exists():
        if not replace:
            raise FileExistsError(f"{root} exists; pass replace=True to rebuild it")
        if not (root / MANIFEST_NAME).is_file():
            raise FileExistsError(f"{root} exists and was not produced by this tool; refusing")
        shutil.rmtree(root)
    for rel, data in files.items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return PackageResult(
        root=root,
        files={k: hashlib.sha256(v).hexdigest() for k, v in files.items()},
        placeholders=placeholders,
    )
