import math
from pathlib import Path

import pytest

from ac_track_exporter.core.diagnostics import Report
from ac_track_exporter.geo.centerline import (
    Centerline,
    CenterlineError,
    centerline_from_route,
    gaussian_smooth,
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
