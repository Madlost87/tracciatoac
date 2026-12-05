"""Command line interface (no Blender required).

    ac-track-exporter inspect FILE.kn5 [--json]
    ac-track-exporter demo OUT_DIR [--slug SLUG] [--replace]
    ac-track-exporter install PACKAGE_DIR --tracks-dir <AC>/content/tracks
                              --backup-dir DIR [--overwrite] [--apply]
    ac-track-exporter osm-fetch --way ID [--way ID ...] --out FILE.osm.json
    ac-track-exporter osm-centerline FILE.osm --way ID [...] [--start-node N] [--end-node N]
                              [--reverse] [--width M] [--spacing M] --out FILE.centerline.json
    ac-track-exporter road FILE.centerline.json OUT_DIR --slug SLUG --name NAME [--no-walls]

OpenStreetMap workflow and licensing: docs/osm-import.md.

Exporting a .blend headless goes through Blender itself:
    blender --background scene.blend --python scripts/blender_export.py -- --help

Exit codes: 0 ok, 1 validation/export errors, 2 usage or I/O errors.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .core.diagnostics import ExportAborted
from .kn5.reader import Kn5ReadError, parse_kn5_file


def _cmd_inspect(args: argparse.Namespace) -> int:
    try:
        parsed = parse_kn5_file(args.file, keep_geometry=False)
    except (Kn5ReadError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    summary = parsed.summary()
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        for key in ("version", "size_bytes", "node_count", "mesh_count", "vertex_count", "triangle_count"):
            print(f"{key:15} {summary[key]}")
        print("textures       ", ", ".join(summary["textures"]))  # type: ignore[arg-type]
        print("materials      ", ", ".join(summary["materials"]))  # type: ignore[arg-type]
        print("tree:")
        for line in summary["tree"]:  # type: ignore[attr-defined]
            print("  " + line)
    return 0


def _cmd_demo(args: argparse.Namespace) -> int:
    from .core.diagnostics import Report
    from .demo import demo_document, demo_metadata
    from .pipeline import export_package

    report = Report()
    doc = demo_document(args.slug, report)
    meta = demo_metadata(args.slug)
    try:
        result = export_package(doc, meta, args.out_dir, report=report, replace=args.replace)
    except ExportAborted as exc:
        print(exc.report.format(), file=sys.stderr)
        return 1
    except FileExistsError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(result.report.format())
    print(f"package written to {result.package.root}")
    print("placeholders:", ", ".join(result.package.placeholders))
    return 0


def _cmd_install(args: argparse.Namespace) -> int:
    from .track.install import InstallError, install

    try:
        plan = install(
            Path(args.package_dir),
            Path(args.tracks_dir),
            Path(args.backup_dir),
            overwrite=args.overwrite,
            dry_run=not args.apply,
        )
    except InstallError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    for action in plan.actions:
        print(("DONE   " if plan.executed else "PLAN   ") + action)
    if not plan.executed:
        print("dry run: nothing changed. Re-run with --apply to install.")
    return 0


def _parse_way_ids(values: list[str]) -> list[int]:
    ids: list[int] = []
    for v in values:
        for part in v.split(","):
            part = part.strip()
            if not part.isdigit():
                raise ValueError(f"invalid way id {part!r}")
            ids.append(int(part))
    return ids


def _cmd_osm_fetch(args: argparse.Namespace) -> int:
    from .geo.osm import OsmError, fetch_overpass

    out = Path(args.out)
    if out.exists() and not args.replace:
        print(f"error: {out} exists (use --replace)", file=sys.stderr)
        return 2
    try:
        ways = _parse_way_ids(args.way)
        print(f"requesting {len(ways)} way(s) from {args.endpoint}")
        raw = fetch_overpass(ways, endpoint=args.endpoint)
    except (OsmError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    out.write_bytes(raw)
    print(f"saved {len(raw)} bytes to {out}  (data: © OpenStreetMap contributors, ODbL 1.0)")
    return 0


def _cmd_osm_centerline(args: argparse.Namespace) -> int:
    from .core.diagnostics import Report
    from .geo.centerline import CenterlineError, centerline_from_route
    from .geo.osm import OsmError, load_osm
    from .geo.route import build_route

    report = Report()
    try:
        data = load_osm(args.input)
        route = build_route(
            data,
            _parse_way_ids(args.way),
            start_node=args.start_node,
            end_node=args.end_node,
            reverse=args.reverse,
            width_override=args.width,
            report=report,
        )
        cl = centerline_from_route(route, spacing_m=args.spacing, smooth_sigma_m=args.smooth, report=report)
    except (OsmError, CenterlineError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    cl.save(args.out)
    print(report.format())
    kind = "loop" if cl.closed else "A->B"
    print(
        f"centerline: {kind}, {cl.length_m:.0f} m, {len(cl.points)} samples every {cl.spacing_m:g} m, "
        f"width {cl.width_m:g} m ({route.width_source})"
    )
    print(f"saved {args.out}  -- contains real coordinates: keep it out of public repositories")
    return 0


def _cmd_road(args: argparse.Namespace) -> int:
    from .core.diagnostics import Report
    from .geo.centerline import Centerline, CenterlineError
    from .geo.road_builder import RoadOptions, road_metadata, road_scene
    from .pipeline import export_package
    from .scenespec import scene_document

    report = Report()
    try:
        cl = Centerline.load(args.centerline)
        spec = road_scene(cl, RoadOptions(verge_width_m=args.verge, walls=not args.no_walls), report)
    except (CenterlineError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    doc = scene_document(spec, args.slug, report)
    meta = road_metadata(cl, args.slug, args.name, args.author)
    try:
        result = export_package(doc, meta, args.out_dir, report=report, replace=args.replace)
    except ExportAborted as exc:
        print(exc.report.format(), file=sys.stderr)
        return 1
    except FileExistsError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(result.report.format())
    print(f"package written to {result.package.root}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="ac-track-exporter", description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("inspect", help="structural dump of a KN5 file")
    s.add_argument("file")
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=_cmd_inspect)

    s = sub.add_parser("demo", help="build the procedural demo track package")
    s.add_argument("out_dir")
    s.add_argument("--slug", default="actx_demo_ring")
    s.add_argument("--replace", action="store_true", help="rebuild an existing package of ours")
    s.set_defaults(func=_cmd_demo)

    s = sub.add_parser("install", help="install a built package (dry run unless --apply)")
    s.add_argument("package_dir")
    s.add_argument("--tracks-dir", required=True, help="<Assetto Corsa>/content/tracks")
    s.add_argument("--backup-dir", required=True, help="where replaced installs are moved (outside content/tracks)")
    s.add_argument("--overwrite", action="store_true", help="confirm replacing a previous install of ours")
    s.add_argument("--apply", action="store_true", help="actually perform the installation")
    s.set_defaults(func=_cmd_install)

    s = sub.add_parser("osm-fetch", help="download OSM ways from Overpass (network; sends only the way ids)")
    s.add_argument("--way", action="append", required=True, help="way id (repeatable or comma-separated)")
    s.add_argument("--out", required=True, help="output file, e.g. my_road.osm.json")
    s.add_argument("--endpoint", default="https://overpass-api.de/api/interpreter")
    s.add_argument("--replace", action="store_true")
    s.set_defaults(func=_cmd_osm_fetch)

    s = sub.add_parser("osm-centerline", help="OSM file + way ids -> local metric centerline JSON")
    s.add_argument("input", help=".osm (XML) or Overpass .json")
    s.add_argument("--way", action="append", required=True, help="way id (repeatable or comma-separated)")
    s.add_argument("--start-node", type=int, help="cut the road from this OSM node")
    s.add_argument("--end-node", type=int, help="cut the road up to this OSM node")
    s.add_argument("--reverse", action="store_true", help="invert the driving direction")
    s.add_argument("--width", type=float, help="carriageway width in metres (overrides OSM tags)")
    s.add_argument("--spacing", type=float, default=2.0, help="sample spacing in metres (default 2)")
    s.add_argument("--smooth", type=float, default=0.0, help="Gaussian smoothing sigma in metres (default 0 = off)")
    s.add_argument("--out", required=True)
    s.set_defaults(func=_cmd_osm_centerline)

    s = sub.add_parser("road", help="centerline JSON -> track package (flat road, verges, rails, helpers)")
    s.add_argument("centerline")
    s.add_argument("out_dir")
    s.add_argument("--slug", required=True)
    s.add_argument("--name", required=True)
    s.add_argument("--author", default="")
    s.add_argument("--verge", type=float, default=3.0, help="grass verge width (m)")
    s.add_argument("--no-walls", action="store_true")
    s.add_argument("--replace", action="store_true")
    s.set_defaults(func=_cmd_road)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
