"""Headless export of the open .blend.

    blender --background scene.blend --python-exit-code 2 \
        --python scripts/blender_export.py -- --out build/ [--config ac_track.json]
        [--slug my_track --name "My Track"] [--validate-only] [--replace]

Exit codes: 0 ok, 1 validation errors (nothing written), 2 crash.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bootstrap import bootstrap, script_args  # noqa: E402

bootstrap()

import bpy  # noqa: E402

from ac_track_exporter.addon.blender_adapter import collect_document  # noqa: E402
from ac_track_exporter.core.config import ProjectConfig  # noqa: E402
from ac_track_exporter.core.diagnostics import ExportAborted  # noqa: E402
from ac_track_exporter.core.model import TrackMetadata  # noqa: E402
from ac_track_exporter.pipeline import export_package, validate  # noqa: E402


def main() -> int:
    p = argparse.ArgumentParser(prog="blender_export.py")
    p.add_argument("--out", help="output folder for the track package")
    p.add_argument("--config", help="ac_track.json")
    p.add_argument("--slug")
    p.add_argument("--name")
    p.add_argument("--pitboxes", type=int, default=1)
    p.add_argument("--validate-only", action="store_true")
    p.add_argument("--replace", action="store_true")
    a = p.parse_args(script_args())

    cfg = ProjectConfig.load(a.config) if a.config else None
    if cfg:
        meta = cfg.track
    elif a.slug and a.name:
        meta = TrackMetadata(slug=a.slug, name=a.name, pitboxes=a.pitboxes)
    else:
        p.error("give --config or both --slug and --name")
    collected = collect_document(bpy.context, meta, cfg)
    surfaces = cfg.surfaces if cfg else None
    if a.validate_only:
        report = validate(collected.document, meta, surfaces, collected.report)
        print(report.format())
        return 1 if report.has_errors else 0
    if not a.out:
        p.error("--out is required unless --validate-only")
    try:
        result = export_package(collected.document, meta, a.out, surfaces, collected.report, replace=a.replace)
    except ExportAborted as exc:
        print(exc.report.format())
        return 1
    print(result.report.format())
    print(f"package: {result.package.root}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
