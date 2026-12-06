"""Twilight-controlled CSP lighting for Mizzole and Castagne.

Light sources sit on the meshes ``furniture_adapter.place_furniture`` built (its ``night`` list):
street lamps, the organisers' red and green marker lights, the fans' fire barrels and their
coloured smoke flares (``Particles_Flare``, lit day and night). The two start/finish gantries
have no lamp mesh and keep a fixed light each.
"""
from __future__ import annotations

import bisect
import math
from collections.abc import Sequence
from typing import Any

from ..core.model import Vec3

# Fans' smoke flares, CSP colour 0..1 (same keys as furniture_adapter.FLARE_COLOURS).
FLARE_RGB = {"red": (1.0, 0.12, 0.08), "pink": (0.95, 0.1, 0.55), "yellow": (1.0, 0.85, 0.1),
             "green": (0.15, 0.9, 0.25), "blue": (0.15, 0.35, 1.0)}

TWILIGHT = "ACTX_MIZZOLE_TWILIGHT"
LED_BLINK = "ACTX_MIZZOLE_LED_BLINK"
FLAME = "ACTX_MIZZOLE_FLAME"

# Gantry lights without a lamp mesh: plan distance, side (+1 left), label, reach in metres.
_GANTRIES = (
    (60, -1, "Mizzole, portale di partenza", 27),
    (7268, -1, "Castagne, portale di arrivo", 26),
)
# Fallback when the furniture layout is missing (unit tests, other projects).
_LIGHTS = (
    (8, -1, "Mizzole, Bar Sport", 24),
    (34, 1, "Mizzole, griglia", 26),
    (90, 1, "Mizzole, uscita dal paese", 24),
    (7304, 1, "Castagne, ingresso al borgo", 24),
    (7350, -1, "Castagne, piazza Marconi", 30),
    (7364, 1, "Castagne, sagrato", 25),
)
LED_RGB = {"red": (255, 40, 20), "green": (40, 255, 90)}
# ksEmissive added by CSP at night; the lens is a white swatch so the colour is the emissive one.
LED_EMISSIVE = {"red": "160, 10, 4", "green": "10, 140, 30"}
LAMP_RANGE_M = 40
# Verona's sky glow: city centre (45.438 N, 10.993 E) seen from the track origin, in km
# (x east, z south, as in CSP's own track configs); Sol reads it for the night sky.
LIGHT_POLLUTION = """
[LIGHT_POLLUTION]
RELATIVE_POSITION = -7.0, 0, 5.3
DENSITY = 0.5
RADIUS_KM = 6
COLOR = 1.0, 0.72, 0.45
"""

_CONDITIONS = f"""
[CONDITION_0]
NAME = {TWILIGHT}
INPUT = SUN
LUT = (|0=0|83=0|88=0.25|94=1|180=1|)
LAG = 0.97

[CONDITION_1]
NAME = {LED_BLINK}
INPUT = SUN
LUT = (|0=0|83=0|88=0.25|94=1|180=1|)
LAG = 0.97
FLASHING_FREQUENCY = 0.8
FLASHING_SMOOTHNESS = 4
FLASHING_MIN_VALUE = 0.05

[CONDITION_2]
NAME = {FLAME}
INPUT = ONE
FLASHING_FREQUENCY = 1
FLASHING_SMOOTHNESS = 0.8
FLASHING_SKIP_OFF_STATE = 1
FLASHING_NOISE_AMPLITUDE = 2
FLASHING_NOISE_BOUND = 10
FLASHING_NOISE_SPEED = 200
FLASHING_MIN_VALUE = 0.6
"""


def _kn5(x: float, y: float, z: float) -> str:
    """Blender (east, north, up) to KN5 (east, up, south)."""
    return f"{x:.3f}, {z:.3f}, {-y:.3f}"


def _lamp(number: int, label: str, pos: Vec3, nx: float, ny: float, side: int, reach: float) -> str:
    return f"""
[LIGHT_{number}]
ACTIVE = 1
DESCRIPTION = {label}
POSITION = {_kn5(*pos)}
DIRECTION = {-nx*side*.27:.3f}, -1, {ny*side*.27:.3f}
COLOR = 255, 218, 172, 0.16
RANGE = {reach}
SPOT = 140
SPOT_SHARPNESS = 0.3
FADE_AT = 320
FADE_SMOOTH = 60
CONDITION = {TWILIGHT}
"""


def _route_spot(points: Sequence[Vec3], widths: Sequence[float], arc: list[float], station: float,
                side: int) -> tuple[Vec3, float, float] | None:
    if station >= arc[-1]:
        return None
    i = bisect.bisect_right(arc, station) - 1
    a, b = points[i:i + 2]
    dx, dy = b[0] - a[0], b[1] - a[1]
    span = arc[i + 1] - arc[i]
    t = (station - arc[i]) / span
    nx, ny = -dy / span, dx / span
    offset = side * (widths[i] / 2 + 1.1)
    pos = (a[0] + t * dx + nx * offset, a[1] + t * dy + ny * offset, a[2] + t * (b[2] - a[2]) + 5.7)
    return pos, nx, ny


def night_config(points: Sequence[Vec3], widths: Sequence[float],
                 night: Sequence[dict[str, Any]] | None = None) -> str:
    """Return local CSP INI sections. KN5 coordinates are east, up, south."""
    arc = [0.0]
    for a, b in zip(points, points[1:], strict=False):
        arc.append(arc[-1] + math.dist(a[:2], b[:2]))
    night = list(night or [])
    blocks = [LIGHT_POLLUTION, _CONDITIONS]
    number = 0
    fixed = _GANTRIES if any(n["kind"] == "lamp" for n in night) else _GANTRIES + _LIGHTS
    for station, side, label, reach in sorted(fixed):
        spot = _route_spot(points, widths, arc, station, side)
        if spot is not None:
            blocks.append(_lamp(number, label, spot[0], spot[1], spot[2], side, reach + 10))
            number += 1
    for n in night:
        if n["kind"] != "lamp":
            continue
        ox, oy = n["outward"]
        side = int(n["side"])
        # outward = normal * side, so the road normal is outward * side
        blocks.append(_lamp(number, f"Lampione a {n['station_m']:.0f} m", n["position"],
                            ox * side, oy * side, side, LAMP_RANGE_M))
        number += 1
    for n in night:
        if n["kind"] != "led":
            continue
        r, g, b = LED_RGB[n["variant"]]
        blocks.append(f"""
[LIGHT_{number}]
ACTIVE = 1
DESCRIPTION = Lucetta {n['variant']} a {n['station_m']:.0f} m
POSITION = {_kn5(*n['position'])}
COLOR = {r}, {g}, {b}, 0.06
RANGE = 8
SPOT = 0
SPECULAR_MULT = 0
FADE_AT = 160
FADE_SMOOTH = 30
CONDITION = {LED_BLINK if n['variant'] == 'red' else TWILIGHT}
""")
        number += 1
    adjustment = 1
    for colour in ("red", "green"):
        if any(n["kind"] == "led" and n["variant"] == colour for n in night):
            blocks.append(f"""
[MATERIAL_ADJUSTMENT_{adjustment}]
ACTIVE = 1
DESCRIPTION = Lucette {colour} degli organizzatori
MATERIALS = mat_led_{colour}
KEY_0 = ksEmissive
VALUE_0 = {LED_EMISSIVE[colour]}
VALUE_0_OFF = ORIGINAL
CONDITION = {LED_BLINK if colour == 'red' else TWILIGHT}
""")
            adjustment += 1
    barrels = [n for n in night if n["kind"] == "fire_barrel"]
    if barrels:
        blocks.append(f"""
[MATERIAL_ADJUSTMENT_{adjustment}]
ACTIVE = 1
DESCRIPTION = Braci nei bidoni dei tifosi
MATERIALS = mat_fire_glow
KEY_0 = ksEmissive
VALUE_0 = 40, 12, 2
VALUE_0_OFF = ORIGINAL
CONDITION = {FLAME}
""")
    flares = [n for n in night if n["kind"] == "flare"]
    if barrels or flares:
        blocks.append("\n[INCLUDE: common/particles_track.ini]\n")
    for k, n in enumerate(barrels):
        # CSP preset: flame, smoke, sparks, heat shimmer and a flickering 10 m light.
        blocks.append(f"""
[ACTX_FIRE_{k} : Particles_Bonfire]
Position = {_kn5(*n['position'])}
""")
    for k, n in enumerate(flares):
        # CSP preset: coloured smoke, sparks and a flickering 12 m light; always burning.
        r, g, b = FLARE_RGB[n["variant"]]
        blocks.append(f"""
[ACTX_FLARE_{k} : Particles_Flare]
Position = {_kn5(*n['position'])}
Color = {r}, {g}, {b}
""")
    return "".join(blocks)
