"""Road markings from the Street View survey, and the roadside props atlas layout."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from ac_track_exporter.track.props_atlas import ATLAS_PX, REGIONS, SWATCH, region_uv, swatch_uv
from ac_track_exporter.track.road_markings import CENTRE_KINDS, EDGE_KINDS, build_markings

ROOT = Path(__file__).resolve().parents[2]
WIDTH = 6.0


def straight(length: float = 200.0, step: float = 2.0):
    n = int(length / step) + 1
    points = [(i * step, 0.0, 0.0) for i in range(n)]
    frames = [((1.0, 0.0), (0.0, 1.0)) for _ in range(n)]
    return points, [WIDTH] * n, frames


def painted(marker, lateral: float | None = None, width: float = 0.12) -> float:
    """Metres of ``width`` m paint along the road (optionally only lines centred at ``lateral``)."""
    total = 0.0
    for face in marker.faces:
        ra, rb, lb, la = (marker.positions[i] for i in face)
        centre_y = (ra[1] + la[1]) / 2
        if abs(math.dist(ra[:2], la[:2]) - width) > 1e-6:
            continue
        if lateral is None or abs(centre_y - lateral) < 1e-6:
            total += math.dist(ra[:2], rb[:2])
    return total


def test_dashes_follow_the_pattern() -> None:
    m, stats = build_markings(*straight(), {"centre": [[0, 120, "dash"]]})
    assert painted(m) == pytest.approx(10 * 4.5)  # a dash every 12 m: 0, 12, ..., 108
    assert stats["centre_m"] == 120


def test_double_line_is_two_solid_lines() -> None:
    m, _ = build_markings(*straight(), {"centre": [[10, 60, "double"]]})
    assert painted(m, 0.11) == pytest.approx(50)
    assert painted(m, -0.11) == pytest.approx(50)


def test_edge_lines_sit_inside_the_carriageway() -> None:
    spec = {"edge_inset_m": 0.15, "edge_left": [[0, 100, "solid"]], "edge_right": [[0, 40, "dash"]]}
    m, stats = build_markings(*straight(), spec)
    assert painted(m, WIDTH / 2 - 0.15) == pytest.approx(100)
    # 1.5 m paint, 1.5 m gap: 14 dashes, the last one cut at 40 m
    assert painted(m, -(WIDTH / 2 - 0.15)) == pytest.approx(13 * 1.5 + 1.0)
    assert stats["edge_m"] == 140


def test_faces_are_counter_clockwise_from_above() -> None:
    spec = {"centre": [[0, 50, "solid"]], "crossings": [{"station_m": 100}],
            "transverse_bars": [{"start_m": 150, "spacing_m": [4, 3], "depth_m": 0.5}]}
    m, stats = build_markings(*straight(), spec)
    assert stats["bars"] == 3
    for face in m.faces:
        xy = [m.positions[i][:2] for i in face]
        area = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(xy, xy[1:] + xy[:1], strict=True))
        assert area > 0


def test_crossing_interrupts_the_long_lines() -> None:
    spec = {"centre": [[0, 200, "solid"]], "edge_left": [[0, 200, "solid"]],
            "crossings": [{"station_m": 100, "length_m": 3.0}]}
    m, stats = build_markings(*straight(), spec)
    assert stats["crossings"] == 1
    assert painted(m, 0.0) == pytest.approx(200 - 5.0)  # 3 m crossing + 1 m each side
    assert painted(m, WIDTH / 2 - 0.15) == pytest.approx(200 - 5.0)
    assert painted(m, width=0.5) == pytest.approx(5 * 3.0)  # (6 m - 2 x 0.3 m inset) -> 5 stripes


def test_unknown_kind_is_rejected() -> None:
    with pytest.raises(ValueError):
        build_markings(*straight(), {"centre": [[0, 10, "zigzag"]]})
    with pytest.raises(ValueError):
        build_markings(*straight(), {"edge_left": [[20, 10, "solid"]]})


def test_survey_file_is_consistent() -> None:
    spec = json.loads((ROOT / "assets" / "mizzole-markings-streetview.json").read_text("utf-8"))
    for key, kinds in (("centre", CENTRE_KINDS), ("edge_left", EDGE_KINDS), ("edge_right", EDGE_KINDS)):
        rows = spec[key]
        assert all(kind in kinds and 0 <= s0 < s1 <= 7500 for s0, s1, kind in rows), key
        assert all(a[1] <= b[0] for a, b in zip(rows, rows[1:], strict=False)), f"{key} overlaps"
    m, stats = build_markings(*straight(7500.0), spec)
    assert stats["crossings"] == len(spec["crossings"]) and m.faces


def test_atlas_regions_are_disjoint_and_inside() -> None:
    rects = list(REGIONS.items())
    for name, (x0, y0, x1, y1) in rects:
        assert 0 <= x0 < x1 <= ATLAS_PX and 0 <= y0 < y1 <= ATLAS_PX, name
        u0, v0, u1, v1 = region_uv(name)
        assert 0 < u0 < u1 < 1 and 0 < v0 < v1 < 1
    for i, (a, ra) in enumerate(rects):
        for b, rb in rects[i + 1:]:
            overlap = min(ra[2], rb[2]) > max(ra[0], rb[0]) and min(ra[3], rb[3]) > max(ra[1], rb[1])
            assert not overlap, (a, b)


def test_swatches_stay_inside_the_swatch_block() -> None:
    x0, y0, x1, y1 = REGIONS["swatches"]
    for name in SWATCH:
        u0, v0, u1, v1 = swatch_uv(name)
        assert x0 <= u0 * ATLAS_PX < u1 * ATLAS_PX <= x1
        assert y0 <= (1 - v1) * ATLAS_PX < (1 - v0) * ATLAS_PX <= y1
