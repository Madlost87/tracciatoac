import math
from pathlib import Path

import pytest

from ac_track_exporter.core.diagnostics import Report
from ac_track_exporter.geo.centerline import (
    Centerline,
    CenterlineError,
    centerline_from_route,
    continuous_grade,
    gaussian_smooth,
    repair_bumps,
    resample,
    turn_radii,
)
from ac_track_exporter.geo.osm import load_osm
from ac_track_exporter.geo.projection import LocalFrame
from ac_track_exporter.geo.route import build_route

FIXTURE = Path(__file__).parents[1] / "fixtures" / "synthetic_road.osm"
# Synthetic road: 400 m straight + quarter circle R = 60 m + 500 m straight.
EXPECTED_LENGTH = 400 + math.pi / 2 * 60 + 500


@pytest.fixture(scope="module")
def route():
    return build_route(load_osm(FIXTURE), [101, 102, 103])


def test_length_and_uniform_spacing(route):
    cl = centerline_from_route(route, spacing_m=2.0)
    assert cl.length_m == pytest.approx(EXPECTED_LENGTH, rel=0.01)
    steps = [math.dist(a, b) for a, b in zip(cl.points, cl.points[1:], strict=False)]
    assert max(steps) - min(steps) < 0.05


def test_passes_through_osm_nodes_without_smoothing(route):
    cl = centerline_from_route(route, spacing_m=1.0)
    frame = LocalFrame(cl.origin_lat, cl.origin_lon)
    for lat, lon in route.latlon:
        x, y = frame.to_local(lat, lon)
        assert min(math.dist((x, y), p[:2]) for p in cl.points) < 0.6  # <= half spacing


def test_ends_preserved(route):
    cl = centerline_from_route(route, spacing_m=2.0, smooth_sigma_m=6.0)
    frame = LocalFrame(cl.origin_lat, cl.origin_lon)
    assert math.dist(cl.points[0][:2], frame.to_local(*route.latlon[0])) < 1e-6
    assert math.dist(cl.points[-1][:2], frame.to_local(*route.latlon[-1])) < 1e-6


def test_smoothing_recovers_arc_radius_with_small_shift(route):
    rep = Report()
    cl = centerline_from_route(route, spacing_m=2.0, smooth_sigma_m=8.0, report=rep)
    rmin = min(r for r in turn_radii(cl.points, False, 2.0) if math.isfinite(r))
    assert 54 < rmin < 63  # true radius 60 m
    shift = next(i for i in rep.issues if i.code == "CL_SMOOTH_SHIFT")
    assert float(shift.message.split("up to ")[1].split(" m")[0]) < 1.0


def test_smoothing_keeps_straight_line_straight():
    pts = [(0.0, float(y)) for y in range(0, 100, 2)]
    out, shift = gaussian_smooth(pts, False, 2.0, 6.0)
    assert shift < 1e-9 and out[0] == pts[0]


def test_closed_loop_resampling():
    square = [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)]
    pts = resample(square, True, 1.0)
    assert len(pts) == 40 and pts[0] == (0.0, 0.0)


def test_json_round_trip(tmp_path, route):
    cl = centerline_from_route(route)
    path = tmp_path / "x.centerline.json"
    cl.save(path)
    back = Centerline.load(path)
    assert back.closed == cl.closed and len(back.points) == len(cl.points)
    assert back.source["attribution"].startswith("©")
    assert back.length_m == pytest.approx(cl.length_m, abs=0.01)


@pytest.mark.parametrize(
    "mutate",
    [
        lambda d: d.update(schema_version=9),
        lambda d: d.update(points=[[0, 0, 0]]),
        lambda d: d.pop("width_m"),
        lambda d: d.update(points=[[0, 0, 0], ["nan", 1, 0]]),
    ],
)
def test_invalid_centerline(route, mutate):
    d = centerline_from_route(route).to_dict()
    mutate(d)
    with pytest.raises(CenterlineError):
        Centerline.from_dict(d)


def test_flat_warning(route):
    rep = Report()
    centerline_from_route(route, report=rep)
    assert "CL_FLAT" in rep.codes()


def _hill_with_dip(n: int = 1500, spacing: float = 2.0) -> list[float]:
    # 3 km climbing hill (radius ~4.5 km) with one 0.5 m, 14 m long dip at 1500 m.
    out = []
    for i in range(n):
        x = i * spacing
        out.append(0.06 * x + 30.0 * math.sin(2 * math.pi * x / 3000.0))
        if abs(x - 1500.0) < 7.0:
            out[-1] -= 0.5 * math.cos(math.pi * (x - 1500.0) / 14.0) ** 2
    return out


def test_repair_bumps_fixes_only_the_jolt():
    profile = _hill_with_dip()
    fixed, stretches = repair_bumps(profile, 2.0, 100.0)
    assert len(stretches) == 1
    a, b = stretches[0]
    assert a < 1500.0 < b and b - a < 120.0
    untouched = [i for i in range(len(profile)) if not a <= i * 2.0 <= b]
    assert all(fixed[i] == profile[i] for i in untouched)  # bit for bit
    curv = [abs(fixed[i - 3] - 2 * fixed[i] + fixed[i + 3]) / 36.0 for i in range(3, len(fixed) - 3)]
    assert 1 / max(curv) >= 100.0
    assert max(abs(x - y) for x, y in zip(fixed, profile, strict=True)) < 0.6


def test_repair_bumps_leaves_smooth_profiles_alone():
    smooth = [0.08 * 2.0 * i + 20.0 * math.sin(i / 300.0) for i in range(1000)]
    fixed, stretches = repair_bumps(smooth, 2.0, 100.0)
    assert stretches == [] and fixed == smooth
    assert repair_bumps(smooth, 2.0, 0.0) == (smooth, [])


def test_continuous_grade_removes_dunes_and_keeps_the_ends():
    # 300 m climb at 5 % with 35 m grade waves between 120 and 240 m
    z = [0.05 * 2.0 * i + (0.3 * math.sin(2 * math.pi * 2.0 * i / 35.0) if 60 < i < 120 else 0.0)
         for i in range(150)]
    fixed = continuous_grade(z, 2.0, [(100.0, 260.0)])
    assert fixed[:51] == z[:51] and fixed[130:] == z[130:]  # bit for bit outside
    grades = [(b - a) / 2.0 for a, b in zip(fixed[50:131], fixed[51:131], strict=False)]
    assert all(0.04 < g < 0.06 for g in grades)  # one steady climb, no waves
    with pytest.raises(ValueError):
        continuous_grade(z, 2.0, [(0.0, 50.0)])


def test_forced_grade_descends_then_rejoins_the_measured_profile():
    from ac_track_exporter.geo.centerline import forced_grade

    flat = [10.0] * 200  # 2 m samples, 400 m of flat road
    z = forced_grade(flat, 2.0, [(100.0, 180.0, -1.5, 260.0)])
    assert z[:50] == flat[:50] and z[131:] == flat[131:]  # untouched outside 100-260 m
    assert z[90] == pytest.approx(10.0 - 0.015 * 80)
    assert all(b < a for a, b in zip(z[51:90], z[52:91], strict=True))  # continuous descent
    with pytest.raises(ValueError):
        forced_grade(flat, 2.0, [(100.0, 180.0, -1.5, 500.0)])
