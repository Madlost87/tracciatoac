"""Physical surfaces: mesh-name parsing and data/surfaces.ini generation.

Naming rule (community-documented, docs/validation-rules.md §SURF):
a mesh whose name is ``<digits><KEY>[_<anything>]`` with digits >= 1 is a
physics mesh with surface ``KEY``; e.g. ``1ROAD_main`` -> ``ROAD``.

``WALL`` is a special collision type. Following KinG-InFeT's tested pipeline
and Kunos tracks, it is NOT written to surfaces.ini (a ``KEY=WALL`` entry is
reported to make walls drivable). Certainty: probable, in-game test pending.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, fields

_PHYS_RE = re.compile(r"^(?P<num>[0-9]+)(?P<key>[A-Za-z][A-Za-z0-9\-]*)(?:_.*)?$")

WALL_KEY = "WALL"


@dataclass(frozen=True)
class PhysicsName:
    number: int
    key: str


def parse_physics_name(mesh_name: str) -> PhysicsName | None:
    """Return the surface key of a physics mesh name, or ``None`` for visual-only meshes.

    ``_SUB<n>`` suffixes added by the exporter are irrelevant: the key ends at
    the first underscore.
    """
    m = _PHYS_RE.match(mesh_name)
    if not m:
        return None
    return PhysicsName(int(m.group("num")), m.group("key"))


@dataclass(frozen=True)
class SurfaceDef:
    """One ``[SURFACE_n]`` section. Field names map 1:1 to INI keys (upper-cased).

    Default numbers are initial values to be tuned in-game, not measurements.
    """

    key: str
    friction: float = 0.98
    damping: float = 0.0
    wav: str = ""
    wav_pitch: float = 0.0
    ff_effect: str = "NULL"
    dirt_additive: float = 0.0
    is_valid_track: bool = True
    is_pitlane: bool = False
    black_flag_time: float = 0.0
    sin_height: float = 0.0
    sin_length: float = 0.0
    vibration_gain: float = 0.0
    vibration_length: float = 0.0


DEFAULT_SURFACES: dict[str, SurfaceDef] = {
    "ROAD": SurfaceDef("ROAD", friction=0.98),
    "KERB": SurfaceDef(
        "KERB", friction=0.93, wav="kerb.wav", wav_pitch=1.3, ff_effect="KERB",
        sin_height=0.005, sin_length=0.15, vibration_gain=0.5, vibration_length=0.15,
    ),
    "GRASS": SurfaceDef(
        "GRASS", friction=0.60, damping=0.10, wav="grass.wav", ff_effect="GRASS",
        dirt_additive=0.5, is_valid_track=False, vibration_gain=0.3, vibration_length=0.5,
    ),
    "SAND": SurfaceDef(
        "SAND", friction=0.60, damping=0.20, wav="sand.wav", ff_effect="NULL",
        dirt_additive=0.8, is_valid_track=False, vibration_gain=0.3, vibration_length=0.5,
    ),
    "PIT": SurfaceDef("PIT", friction=0.98, is_pitlane=True),
}


def _fmt(value: object) -> str:
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, float):
        text = f"{value:.6f}".rstrip("0").rstrip(".")
        return text if text not in ("", "-0") else "0"
    return str(value)


def render_surfaces_ini(surfaces: list[SurfaceDef]) -> str:
    """Render sections in the given order; deterministic, CRLF-free, trailing newline."""
    out: list[str] = []
    for i, s in enumerate(surfaces):
        if s.key == WALL_KEY:
            raise ValueError("WALL must not be defined in surfaces.ini (see module docstring)")
        out.append(f"[SURFACE_{i}]")
        for f in fields(s):
            out.append(f"{f.name.upper()}={_fmt(getattr(s, f.name))}")
        out.append("")
    return "\n".join(out)


def surfaces_for_keys(keys: set[str], custom: dict[str, SurfaceDef] | None = None) -> list[SurfaceDef]:
    """Surface definitions for every used key except WALL, sorted by key.

    Raises ``KeyError`` for keys with no default and no custom definition.
    """
    table = dict(DEFAULT_SURFACES)
    if custom:
        table.update(custom)
    result = []
    for key in sorted(keys - {WALL_KEY}):
        if key not in table:
            raise KeyError(key)
        result.append(table[key])
    return result
