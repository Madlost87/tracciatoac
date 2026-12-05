"""Validate / Export / Install operators. Thin wrappers around the pure pipeline."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy

from ..core.config import ConfigError, ProjectConfig
from ..core.diagnostics import ExportAborted, Report, Severity
from ..core.model import TrackMetadata
from ..pipeline import export_package, validate
from ..track.install import InstallError, install
from .blender_adapter import collect_document

#: Last report, kept in memory only (never written into the .blend).
LAST_REPORT: dict[str, Any] = {"text": "", "errors": 0, "warnings": 0}


def _resolve(context: Any) -> tuple[TrackMetadata, ProjectConfig | None]:
    s = context.scene.ac_track
    if s.config_path:
        cfg = ProjectConfig.load(bpy.path.abspath(s.config_path))
        return cfg.track, cfg
    meta = TrackMetadata(
        slug=s.slug, name=s.track_name, author=s.author, description=s.description, pitboxes=s.pitboxes
    )
    return meta, None


def _publish(op: Any, report: Report) -> None:
    LAST_REPORT["text"] = report.format()
    LAST_REPORT["errors"] = len(report.by_severity(Severity.ERROR))
    LAST_REPORT["warnings"] = len(report.by_severity(Severity.WARNING))
    print("[ac_track_exporter]\n" + report.format())
    for issue in report.issues:
        level = {"error": "ERROR", "warning": "WARNING", "hint": "INFO"}[issue.severity.value]
        op.report({level}, issue.format())


class ACTX_OT_validate(bpy.types.Operator):
    bl_idname = "ac_track.validate"
    bl_label = "Validate Track"
    bl_description = "Check the scene for problems that would break the AC export"

    def execute(self, context: Any) -> set[str]:
        try:
            meta, cfg = _resolve(context)
        except ConfigError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        collected = collect_document(context, meta, cfg)
        report = validate(collected.document, meta, cfg.surfaces if cfg else None, collected.report)
        _publish(self, report)
        return {"FINISHED"}


class ACTX_OT_export(bpy.types.Operator):
    bl_idname = "ac_track.export"
    bl_label = "Export KN5"
    bl_description = "Validate, then build the track folder (KN5 + data + ui) in the output folder"

    def execute(self, context: Any) -> set[str]:
        s = context.scene.ac_track
        try:
            meta, cfg = _resolve(context)
        except ConfigError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        collected = collect_document(context, meta, cfg)
        out = Path(bpy.path.abspath(s.output_dir))
        try:
            result = export_package(
                collected.document, meta, out, cfg.surfaces if cfg else None,
                collected.report, replace=s.replace_output,
            )
        except ExportAborted as exc:
            _publish(self, exc.report)
            self.report({"ERROR"}, "Export aborted: see errors above")
            return {"CANCELLED"}
        except FileExistsError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        _publish(self, result.report)
        self.report({"INFO"}, f"Track folder written: {result.package.root}")
        return {"FINISHED"}


class ACTX_OT_install(bpy.types.Operator):
    bl_idname = "ac_track.install"
    bl_label = "Install/Test in Assetto Corsa"
    bl_description = "Copy the built track folder into content/tracks (asks for confirmation)"

    dry_run: bpy.props.BoolProperty(name="Dry run (show plan only)", default=True)
    overwrite: bpy.props.BoolProperty(name="Replace my previous install (with backup)", default=False)

    def invoke(self, context: Any, event: Any) -> set[str]:
        return context.window_manager.invoke_props_dialog(self)

    def execute(self, context: Any) -> set[str]:
        s = context.scene.ac_track
        if not s.tracks_dir:
            self.report({"ERROR"}, "Set 'AC content/tracks' first")
            return {"CANCELLED"}
        package = Path(bpy.path.abspath(s.output_dir)) / s.slug
        try:
            plan = install(
                package,
                Path(bpy.path.abspath(s.tracks_dir)),
                Path(bpy.path.abspath(s.backup_dir)),
                overwrite=self.overwrite,
                dry_run=self.dry_run,
            )
        except InstallError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        for action in plan.actions:
            self.report({"INFO"}, ("DONE " if plan.executed else "PLAN ") + action)
        if plan.executed:
            self.report({"INFO"}, "Installed. Start a Practice session from Content Manager or the AC launcher.")
        return {"FINISHED"}


CLASSES = (ACTX_OT_validate, ACTX_OT_export, ACTX_OT_install)
