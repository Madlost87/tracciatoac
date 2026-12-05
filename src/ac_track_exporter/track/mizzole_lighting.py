"""Twilight-controlled CSP lighting for Mizzole and Castagne."""
from __future__ import annotations

import bisect
import math
from collections.abc import Sequence

from ..core.model import Vec3

# Plan distances along the route, positive offset is left. Rural stretches stay dark.
_LIGHTS = (
    (8, -1, "Mizzole, Bar Sport", 24),
    (34, 1, "Mizzole, griglia", 26),
    (60, -1, "Mizzole, portale di partenza", 27),
    (90, 1, "Mizzole, uscita dal paese", 24),
    (7268, -1, "Castagne, portale di arrivo", 26),
    (7304, 1, "Castagne, ingresso al borgo", 24),
    (7350, -1, "Castagne, piazza Marconi", 30),
    (7364, 1, "Castagne, sagrato", 25),
)


def night_config(points: Sequence[Vec3], widths: Sequence[float]) -> str:
    """Return local CSP INI sections. KN5 coordinates are east, up, south."""
    arc = [0.0]
    for a,b in zip(points,points[1:],strict=False):
        arc.append(arc[-1]+math.dist(a[:2],b[:2]))
    blocks = ["""
[CONDITION_0]
NAME = ACTX_MIZZOLE_TWILIGHT
INPUT = SUN
LUT = (|0=0|83=0|88=0.25|94=1|180=1|)
LAG = 0.97
"""]
    for number,(station,side,label,reach) in enumerate(_LIGHTS):
        if station >= arc[-1]:
            continue
        i = bisect.bisect_right(arc,station)-1
        a,b = points[i:i+2]
        dx,dy = b[0]-a[0],b[1]-a[1]
        span = arc[i+1]-arc[i]
        t = (station-arc[i])/span
        nx,ny = -dy/span,dx/span
        offset = side*(widths[i]/2+1.1)
        x,y,z = a[0]+t*dx+nx*offset,a[1]+t*dy+ny*offset,a[2]+t*(b[2]-a[2])+5.7
        blocks.append(f"""
[LIGHT_{number}]
ACTIVE = 1
DESCRIPTION = {label}
POSITION = {x:.3f}, {z:.3f}, {-y:.3f}
DIRECTION = {-nx*side*.27:.3f}, -1, {ny*side*.27:.3f}
COLOR = 255, 218, 172, 0.075
RANGE = {reach}
SPOT = 113
SPOT_SHARPNESS = 0.48
FADE_AT = 210
FADE_SMOOTH = 45
CONDITION = ACTX_MIZZOLE_TWILIGHT
""")
    return "".join(blocks)
