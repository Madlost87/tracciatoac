"""Road centerline in the local metric frame, plus its JSON file format.

Pipeline: OSM route (lat/lon) -> local TM metres -> centripetal Catmull-Rom
spline through the OSM nodes -> uniform resampling by arc length.

Why a spline: OSM polylines are coarse (a curve may be 4-5 straight segments);
driving over the raw polyline gives kinks. A centripetal Catmull-Rom curve
passes THROUGH every OSM node (the mapped geometry is preserved where it was
measured) and does not overshoot or self-intersect (Yuksel et al. 2011).

Elevation: OSM has none. ``z`` is 0 until a DTM is applied (roadmap M-GEO-2).

File ``centerline.json`` (schema 1) - contains real-world coordinates of the
user's road: keep it OUT of the repository (.gitignore covers *.centerline.json).
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from itertools import pairwise
from pathlib import Path
from typing import Any

from ..core.diagnostics import Report
from .osm import OSM_ATTRIBUTION
from .projection import LocalFrame
from .route import Route

SCHEMA_VERSION = 1
Point = tuple[float, float, float]


class CenterlineError(ValueError):
    pass


@dataclass
class Centerline:
    """Uniformly sampled road axis. Blender space: x east, y north, z up (metres)."""

    points: list[Point]
    closed: bool
    width_m: float
    origin_lat: float
    origin_lon: float
    spacing_m: float
    source: dict[str, Any] = field(default_factory=dict)

    @property
    def length_m(self) -> float:
        pts = self.points + ([self.points[0]] if self.closed else [])
        return sum(math.dist(a, b) for a, b in pairwise(pts))

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "source": self.source,
            "origin": {"lat": self.origin_lat, "lon": self.origin_lon},
            "projection": "transverse_mercator_k1_local",
            "axes": "x=east y=north z=up, metres",
            "closed": self.closed,
            "width_m": self.width_m,
            "spacing_m": self.spacing_m,
            "length_m": round(self.length_m, 3),
            "points": [[round(c, 4) for c in p] for p in self.points],
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Centerline:
        if d.get("schema_version") != SCHEMA_VERSION:
            raise CenterlineError(f"unsupported centerline schema_version {d.get('schema_version')}")
        try:
            pts = [(float(p[0]), float(p[1]), float(p[2])) for p in d["points"]]
            c = cls(
                points=pts,
                closed=bool(d["closed"]),
                width_m=float(d["width_m"]),
                origin_lat=float(d["origin"]["lat"]),
                origin_lon=float(d["origin"]["lon"]),
                spacing_m=float(d["spacing_m"]),
                source=dict(d.get("source", {})),
            )
        except (KeyError, TypeError, ValueError, IndexError) as exc:
            raise CenterlineError(f"malformed centerline: {exc}") from exc
        if len(c.points) < 2 or not all(math.isfinite(v) for p in c.points for v in p):
            raise CenterlineError("centerline needs at least 2 finite points")
        return c

    def save(self, path: str | Path) -> None:
        Path(path).write_text(json.dumps(self.to_dict(), indent=1) + "\n", encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> Centerline:
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise CenterlineError(f"{path}: invalid JSON: {exc}") from exc
        if not isinstance(data, dict):
            raise CenterlineError(f"{path}: top level must be an object")
        return cls.from_dict(data)


def _dedupe(points: list[tuple[float, float]], closed: bool, eps: float = 0.01) -> list[tuple[float, float]]:
    out: list[tuple[float, float]] = []
    for p in points:
        if not out or math.dist(p, out[-1]) > eps:
            out.append(p)
    if closed and len(out) > 1 and math.dist(out[0], out[-1]) <= eps:
        out.pop()
    return out


def _lerp(
    a: tuple[float, float], b: tuple[float, float], ta: float, tb: float, t: float
) -> tuple[float, float]:
    """Barry-Goldman pyramid step: point at parameter t on the segment a(ta)-b(tb)."""
    w = (t - ta) / (tb - ta)
    return (a[0] + (b[0] - a[0]) * w, a[1] + (b[1] - a[1]) * w)


def _catmull_rom(points: list[tuple[float, float]], closed: bool, step: float) -> list[tuple[float, float]]:
    """Dense centripetal Catmull-Rom polyline through ``points`` (alpha = 0.5)."""
    n = len(points)
    if n == 2 and not closed:
        return list(points)

    def ctrl(i: int) -> tuple[float, float]:
        if closed:
            return points[i % n]
        if i < 0:  # reflect to create phantom end points
            return (2 * points[0][0] - points[1][0], 2 * points[0][1] - points[1][1])
        if i >= n:
            return (2 * points[-1][0] - points[-2][0], 2 * points[-1][1] - points[-2][1])
        return points[i]

    out: list[tuple[float, float]] = []
    segments = n if closed else n - 1
    for i in range(segments):
        p0, p1, p2, p3 = ctrl(i - 1), ctrl(i), ctrl(i + 1), ctrl(i + 2)
        t0 = 0.0
        t1 = t0 + max(math.dist(p0, p1), 1e-6) ** 0.5
        t2 = t1 + max(math.dist(p1, p2), 1e-6) ** 0.5
        t3 = t2 + max(math.dist(p2, p3), 1e-6) ** 0.5
        count = max(1, math.ceil(math.dist(p1, p2) / step))
        for k in range(count):
            t = t1 + (t2 - t1) * k / count
            a1, a2, a3 = _lerp(p0, p1, t0, t1, t), _lerp(p1, p2, t1, t2, t), _lerp(p2, p3, t2, t3, t)
            b1, b2 = _lerp(a1, a2, t0, t2, t), _lerp(a2, a3, t1, t3, t)
            out.append(_lerp(b1, b2, t1, t2, t))
    if not closed:
        out.append(points[-1])
    return out


def resample(points: list[tuple[float, float]], closed: bool, spacing: float) -> list[tuple[float, float]]:
    """Uniform arc-length resampling of a polyline. Keeps both ends of open lines."""
    pts = points + ([points[0]] if closed else [])
    cum = [0.0]
    for a, b in pairwise(pts):
        cum.append(cum[-1] + math.dist(a, b))
    total = cum[-1]
    if total <= 0:
        raise CenterlineError("zero-length route")
    count = max(1, round(total / spacing))
    step = total / count
    out: list[tuple[float, float]] = []
    j = 0
    for k in range(count if closed else count + 1):
        s = min(k * step, total)
        while j < len(cum) - 2 and cum[j + 1] < s:
            j += 1
        seg = cum[j + 1] - cum[j]
        w = 0.0 if seg == 0 else (s - cum[j]) / seg
        a, b = pts[j], pts[j + 1]
        out.append((a[0] + (b[0] - a[0]) * w, a[1] + (b[1] - a[1]) * w))
    return out


def gaussian_smooth(
    points: list[tuple[float, float]], closed: bool, spacing: float, sigma_m: float
) -> tuple[list[tuple[float, float]], float]:
    """Gaussian smoothing along the (uniformly sampled) line; returns (points, max shift).

    Open lines are padded by point reflection about each end (p[-k] = 2 p[0] - p[k]),
    which keeps straight ends straight and the end points fixed. The returned
    maximum shift is the largest distance between a sample and its smoothed
    position: the price paid, in metres, for a smoother road.
    """
    if sigma_m <= 0:
        return list(points), 0.0
    n = len(points)
    half = max(1, math.ceil(3 * sigma_m / spacing))
    weights = [math.exp(-0.5 * (k * spacing / sigma_m) ** 2) for k in range(-half, half + 1)]
    total = sum(weights)

    def at(j: int) -> tuple[float, float]:
        if closed:
            return points[j % n]
        if j < 0:
            m = points[min(-j, n - 1)]
            return (2 * points[0][0] - m[0], 2 * points[0][1] - m[1])
        if j >= n:
            m = points[max(2 * (n - 1) - j, 0)]
            return (2 * points[-1][0] - m[0], 2 * points[-1][1] - m[1])
        return points[j]

    out: list[tuple[float, float]] = []
    for i in range(n):
        sx = sy = 0.0
        for k, w in zip(range(-half, half + 1), weights, strict=True):
            q = at(i + k)
            sx += w * q[0]
            sy += w * q[1]
        out.append((sx / total, sy / total))
    if not closed:  # exact, not just up to rounding noise
        out[0], out[-1] = points[0], points[-1]
    shift = max(math.dist(a, b) for a, b in zip(points, out, strict=True))
    return out, shift


#: Chord used to measure turn radius: adjacent 2 m samples are too noisy.
RADIUS_WINDOW_M = 10.0


def turn_radii(points: list[Point], closed: bool, spacing: float = 2.0) -> list[float]:
    """Radius of the circle through samples i-k, i, i+k (k ~ RADIUS_WINDOW_M/2); inf on straights."""
    n = len(points)
    k = max(1, round(RADIUS_WINDOW_M / 2 / spacing))
    idx = range(n) if closed else range(k, n - k)
    radii = []
    for i in idx:
        a, b, c = points[i - k], points[i], points[(i + k) % n]
        ab, bc, ca = math.dist(a[:2], b[:2]), math.dist(b[:2], c[:2]), math.dist(c[:2], a[:2])
        cross = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        radii.append(math.inf if abs(cross) < 1e-9 else ab * bc * ca / (2 * abs(cross)))
    return radii


def centerline_from_route(
    route: Route,
    spacing_m: float = 2.0,
    smooth_sigma_m: float = 0.0,
    report: Report | None = None,
) -> Centerline:
    """Spline through the OSM nodes, resample, optionally smooth.

    ``smooth_sigma_m = 0`` (default) keeps the curve through every mapped node.
    """
    report = report if report is not None else Report()
    if not 0.25 <= spacing_m <= 20.0:
        raise CenterlineError("spacing must be between 0.25 and 20 m")
    lats = [p[0] for p in route.latlon]
    lons = [p[1] for p in route.latlon]
    frame = LocalFrame((min(lats) + max(lats)) / 2, (min(lons) + max(lons)) / 2)
    xy = _dedupe([frame.to_local(la, lo) for la, lo in route.latlon], route.closed)
    if len(xy) < 2:
        raise CenterlineError("route collapses to a single point")
    if not 0.0 <= smooth_sigma_m <= 50.0:
        raise CenterlineError("smoothing sigma must be between 0 and 50 m")
    dense = _catmull_rom(xy, route.closed, spacing_m / 4)
    pts2, shift = gaussian_smooth(resample(dense, route.closed, spacing_m), route.closed, spacing_m, smooth_sigma_m)
    if smooth_sigma_m > 0:
        report.hint("CL_SMOOTH_SHIFT", f"smoothing sigma {smooth_sigma_m:g} m moved the axis by up to {shift:.2f} m")
        if shift > 1.0:
            report.warning("CL_SMOOTH_LARGE", f"smoothing moved the axis by {shift:.2f} m (> 1 m): reduce --smooth")
    points = [(x, y, 0.0) for x, y in pts2]
    cl = Centerline(
        points=points,
        closed=route.closed,
        width_m=route.width_m,
        origin_lat=frame.lat0,
        origin_lon=frame.lon0,
        spacing_m=spacing_m,
        source={
            "kind": "osm",
            "attribution": OSM_ATTRIBUTION,
            "ways": route.way_ids,
            "first_node": route.node_ids[0],
            "last_node": route.node_ids[-1],
            "width_source": route.width_source,
            "smooth_sigma_m": smooth_sigma_m,
            "tags": route.tags_summary,
        },
    )
    radii = [r for r in turn_radii(points, route.closed, spacing_m) if math.isfinite(r)]
    if radii:
        rmin = min(radii)
        report.hint("CL_MIN_RADIUS", f"tightest turn radius ~{rmin:.1f} m")
        if rmin < route.width_m / 2 + 1.0:
            report.warning(
                "CL_TIGHT_TURN",
                f"turn radius {rmin:.1f} m is smaller than half the road width + 1 m: "
                "road edges will fold; check the OSM geometry or reduce the width",
            )
    report.warning("CL_FLAT", "OSM has no elevation: the road is flat (z = 0) until a DTM is applied")
    return cl
