"""Project configuration file (``ac_track.json``) - docs/decisions/0010.

The JSON file is the canonical, versionable, headless-friendly configuration.
Blender scene properties mirror a subset of it for the UI. Precedence when
both exist: CLI arguments > JSON file > Blender properties > defaults.

Unknown keys are rejected (typos must not silently become defaults).
"""

from __future__ import annotations

import json
from dataclasses import fields
from pathlib import Path
from typing import Any

from ..track.surfaces import SurfaceDef
from .model import TrackMetadata

SCHEMA_VERSION = 1
_TOP_KEYS = {"schema_version", "track", "surfaces", "materials"}


class ConfigError(ValueError):
    pass


def _check_keys(obj: dict[str, Any], allowed: set[str], where: str) -> None:
    extra = set(obj) - allowed
    if extra:
        raise ConfigError(f"{where}: unknown key(s) {sorted(extra)}")


def metadata_from_dict(data: dict[str, Any]) -> TrackMetadata:
    allowed = {f.name for f in fields(TrackMetadata)}
    _check_keys(data, allowed, "track")
    if "slug" not in data or "name" not in data:
        raise ConfigError("track: 'slug' and 'name' are required")
    kwargs = dict(data)
    if "tags" in kwargs:
        kwargs["tags"] = tuple(kwargs["tags"])
    if kwargs.get("geotags") is not None:
        kwargs["geotags"] = tuple(float(v) for v in kwargs["geotags"])
    return TrackMetadata(**kwargs)


def surfaces_from_dict(data: dict[str, Any]) -> dict[str, SurfaceDef]:
    allowed = {f.name for f in fields(SurfaceDef)} - {"key"}
    out = {}
    for key, values in data.items():
        if not isinstance(values, dict):
            raise ConfigError(f"surfaces.{key}: expected an object")
        _check_keys(values, allowed, f"surfaces.{key}")
        out[key] = SurfaceDef(key=key, **values)
    return out


class ProjectConfig:
    def __init__(
        self,
        track: TrackMetadata,
        surfaces: dict[str, SurfaceDef] | None = None,
        materials: dict[str, dict[str, Any]] | None = None,
    ) -> None:
        self.track = track
        self.surfaces = surfaces or {}
        #: per-material overrides: {"name": {"shader": ..., "properties": {...}}}
        self.materials = materials or {}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ProjectConfig:
        _check_keys(data, _TOP_KEYS, "config")
        if data.get("schema_version", SCHEMA_VERSION) != SCHEMA_VERSION:
            raise ConfigError(f"unsupported schema_version {data.get('schema_version')}")
        if "track" not in data:
            raise ConfigError("config: 'track' section is required")
        return cls(
            metadata_from_dict(data["track"]),
            surfaces_from_dict(data.get("surfaces", {})),
            data.get("materials", {}),
        )

    @classmethod
    def load(cls, path: str | Path) -> ProjectConfig:
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ConfigError(f"{path}: invalid JSON: {exc}") from exc
        if not isinstance(data, dict):
            raise ConfigError(f"{path}: top level must be an object")
        return cls.from_dict(data)
