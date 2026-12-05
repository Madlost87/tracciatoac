"""Export pipeline shared by the Blender operators, the headless script and the CLI.

    document (from adapter or demo) -> validate -> [abort on errors]
        -> write package folder -> re-parse KN5 (structural self-check)

The pipeline never installs anything; installation is a separate, explicit step
(:mod:`ac_track_exporter.track.install`).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .core.diagnostics import ExportAborted, Report
from .core.model import Kn5Document, TrackMetadata
from .kn5.reader import parse_kn5_file
from .track.package import PackageResult, write_package
from .track.surfaces import SurfaceDef
from .validation.rules import validate_document


@dataclass
class ExportResult:
    report: Report
    package: PackageResult


def validate(
    doc: Kn5Document,
    meta: TrackMetadata,
    custom_surfaces: dict[str, SurfaceDef] | None = None,
    report: Report | None = None,
) -> Report:
    return validate_document(doc, meta, custom_surfaces, report)


def export_package(
    doc: Kn5Document,
    meta: TrackMetadata,
    out_dir: str | Path,
    custom_surfaces: dict[str, SurfaceDef] | None = None,
    report: Report | None = None,
    replace: bool = False,
) -> ExportResult:
    """Validate, then write the package. Raises :class:`ExportAborted` on errors."""
    report = validate(doc, meta, custom_surfaces, report)
    if report.has_errors:
        raise ExportAborted(report)
    package = write_package(doc, meta, out_dir, custom_surfaces, replace=replace)

    parsed = parse_kn5_file(package.root / f"{meta.slug}.kn5", keep_geometry=False)
    expected = (len(doc.textures), len(doc.materials), len(doc.iter_nodes()))
    got = (len(parsed.textures), len(parsed.materials), len(parsed.walk()))
    if expected != got:  # would indicate a writer bug; never expected
        report.error("SELFCHECK", f"re-parsed counts {got} != written {expected}")
        raise ExportAborted(report)
    return ExportResult(report, package)
