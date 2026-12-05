"""White road markings from a Street View survey (assets/mizzole-markings-streetview.json).

Ranges are metres of arc along the centreline. Centre line kinds: ``dash`` (4.5 m paint,
7.5 m gap, extra-urban), ``short_dash`` (3 / 4.5 m, through villages), ``solid``,
``double`` (two solid lines). Edge lines: ``solid`` or ``dash`` (1.5 / 1.5 m across
side-road mouths). Zebra crossings and transverse slow-down bars are listed separately;
centre and edge lines stop 1 m before and after each crossing.

Lines are flat quads ``lift`` above the road (the carriageway is level across), cut at
every centreline sample so they follow the curves; UVs: u across the line, v = metres / 4
for the worn-paint texture.
"""

from __future__ import annotations

import bisect
import math
from collections.abc import Sequence
from typing import Any

Point = tuple[float, float, float]
Frame = tuple[tuple[float, float], tuple[float, float]]

DASHES = {"dash": (4.5, 7.5), "short_dash": (3.0, 4.5), "edge_dash": (1.5, 1.5)}
CENTRE_KINDS = ("dash", "short_dash", "solid", "double")
EDGE_KINDS = ("solid", "dash")


class Marker:
    def __init__(self, points: Sequence[Point], widths: Sequence[float], frames: Sequence[Frame],
                 line_width: float = 0.12, lift: float = 0.008) -> None:
        self.points, self.widths, self.frames = points, widths, frames
        self.arc = [0.0]
        for a, b in zip(points, points[1:], strict=False):
            self.arc.append(self.arc[-1] + math.dist(a[:2], b[:2]))
        self.line_width = line_width
        self.lift = lift
        self.holes: list[tuple[float, float]] = []
        self.positions: list[Point] = []
        self.faces: list[tuple[int, int, int, int]] = []
        self.uvs: list[tuple[tuple[float, float], ...]] = []

    def _at(self, s: float, lateral: float) -> tuple[float, float, float, float, float]:
        """x, y, z, normal x, normal y at station ``s``, ``lateral`` m left of the centre."""
        i = min(len(self.arc) - 2, max(0, bisect.bisect_right(self.arc, s) - 1))
        t = min(1.0, max(0.0, (s - self.arc[i]) / max(1e-9, self.arc[i + 1] - self.arc[i])))
        (x0, y0, z0), (x1, y1, z1) = self.points[i][:3], self.points[i + 1][:3]
        n0, n1 = self.frames[i][1], self.frames[i + 1][1]
        nx, ny = n0[0] + (n1[0] - n0[0]) * t, n0[1] + (n1[1] - n0[1]) * t
        norm = math.hypot(nx, ny) or 1.0
        nx, ny = nx / norm, ny / norm
        return (x0 + (x1 - x0) * t + nx * lateral, y0 + (y1 - y0) * t + ny * lateral,
                z0 + (z1 - z0) * t + self.lift, nx, ny)

    def width_at(self, s: float) -> float:
        i = min(len(self.arc) - 2, max(0, bisect.bisect_right(self.arc, s) - 1))
        t = min(1.0, max(0.0, (s - self.arc[i]) / max(1e-9, self.arc[i + 1] - self.arc[i])))
        return self.widths[i] + (self.widths[i + 1] - self.widths[i]) * t

    def open_spans(self, s0: float, s1: float) -> list[tuple[float, float]]:
        """``[s0, s1]`` minus the holes (pedestrian crossings interrupt the long lines)."""
        spans = [(s0, s1)]
        for h0, h1 in self.holes:
            kept = []
            for a, b in spans:
                if h1 <= a or h0 >= b:
                    kept.append((a, b))
                    continue
                if h0 > a:
                    kept.append((a, h0))
                if h1 < b:
                    kept.append((h1, b))
            spans = kept
        return spans

    def strip(self, s0: float, s1: float, lateral: Any, width: float | None = None, clip: bool = True) -> None:
        """Paint from ``s0`` to ``s1``; ``lateral`` is metres left of centre or f(s)."""
        if clip:
            for a, b in self.open_spans(s0, s1):
                self.strip(a, b, lateral, width, clip=False)
            return
        if s1 - s0 < 0.05:
            return
        half = (width or self.line_width) / 2
        lat = lateral if callable(lateral) else (lambda _s: lateral)
        cuts = [s0] + [a for a in self.arc[bisect.bisect_right(self.arc, s0):bisect.bisect_left(self.arc, s1)]] + [s1]
        for a, b in zip(cuts, cuts[1:], strict=False):
            if b - a < 1e-4:
                continue
            corners = []
            for s in (a, b):
                x, y, z, nx, ny = self._at(s, lat(s))
                corners.append(((x - nx * half, y - ny * half, z), (x + nx * half, y + ny * half, z)))
            (ra, la), (rb, lb) = corners
            first = len(self.positions)
            self.positions.extend([ra, rb, lb, la])  # counter-clockwise seen from above
            self.faces.append((first, first + 1, first + 2, first + 3))
            self.uvs.append(((0.0, a / 4), (0.0, b / 4), (1.0, b / 4), (1.0, a / 4)))

    def pattern(self, s0: float, s1: float, lateral: Any, kind: str) -> None:
        if kind in DASHES:
            paint, gap = DASHES[kind]
            s = s0
            while s < s1:
                self.strip(s, min(s + paint, s1), lateral)
                s += paint + gap
        else:
            self.strip(s0, s1, lateral)

    def zebra(self, s: float, length: float, inset: float = 0.3) -> None:
        """Pedestrian crossing: 0.5 m stripes along the road, 0.5 m apart, across the width."""
        w = self.width_at(s)
        usable = w - 2 * inset
        count = max(1, int((usable + 0.5) // 1.0))
        start = -((count - 1) * 1.0) / 2
        for k in range(count):
            self.strip(s - length / 2, s + length / 2, start + k * 1.0, width=0.5, clip=False)

    def bar(self, s: float, depth: float, inset: float = 0.25) -> None:
        """A transverse band ``depth`` m long across the carriageway."""
        w = self.width_at(s)
        x0, y0, z0, nx, ny = self._at(s, 0.0)
        x1, y1, _, _, _ = self._at(s + depth, 0.0)
        half = w / 2 - inset
        first = len(self.positions)
        self.positions.extend([(x0 - nx * half, y0 - ny * half, z0), (x1 - nx * half, y1 - ny * half, z0),
                               (x1 + nx * half, y1 + ny * half, z0), (x0 + nx * half, y0 + ny * half, z0)])
        self.faces.append((first, first + 1, first + 2, first + 3))
        self.uvs.append(((0.0, 0.0), (0.0, depth / 4), (1.0, depth / 4), (1.0, 0.0)))


def build_markings(points: Sequence[Point], widths: Sequence[float], frames: Sequence[Frame],
                   spec: dict[str, Any]) -> tuple[Marker, dict[str, float]]:
    m = Marker(points, widths, frames, float(spec.get("line_width_m", 0.12)))
    inset = float(spec.get("edge_inset_m", 0.15))
    length = m.arc[-1]
    stats = {"centre_m": 0.0, "edge_m": 0.0, "crossings": 0, "bars": 0}
    for crossing in spec.get("crossings", []):  # centre and edge lines stop 1 m short of a crossing
        s, half = float(crossing["station_m"]), float(crossing.get("length_m", 3.0)) / 2
        m.holes.append((s - half - 1.0, s + half + 1.0))
    for s0, s1, kind in spec.get("centre", []):
        if kind not in CENTRE_KINDS or not 0 <= s0 < s1:
            raise ValueError(f"Invalid centre-line range {(s0, s1, kind)}")
        s1 = min(s1, length)
        if kind == "double":
            for off in (-0.11, 0.11):
                m.pattern(s0, s1, off, "solid")
        else:
            m.pattern(s0, s1, 0.0, kind)
        stats["centre_m"] += s1 - s0
    for key, side in (("edge_left", 1), ("edge_right", -1)):
        for s0, s1, kind in spec.get(key, []):
            if kind not in EDGE_KINDS or not 0 <= s0 < s1:
                raise ValueError(f"Invalid edge-line range {(s0, s1, kind)}")
            s1 = min(s1, length)
            m.pattern(s0, s1, lambda s, side=side: side * (m.width_at(s) / 2 - inset),
                      "edge_dash" if kind == "dash" else "solid")
            stats["edge_m"] += s1 - s0
    for crossing in spec.get("crossings", []):
        m.zebra(float(crossing["station_m"]), float(crossing.get("length_m", 3.0)))
        stats["crossings"] += 1
    for bars in spec.get("transverse_bars", []):
        s = float(bars["start_m"])
        for spacing in [0.0] + list(bars.get("spacing_m", [])):
            s += spacing
            m.bar(s, float(bars.get("depth_m", 0.5)))
            stats["bars"] += 1
    return m, stats
