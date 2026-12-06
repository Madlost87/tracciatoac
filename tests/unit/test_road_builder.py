import math
from pathlib import Path

import pytest

from ac_track_exporter.core.diagnostics import Report
from ac_track_exporter.geo.centerline import centerline_from_route
from ac_track_exporter.geo.osm import load_osm
from ac_track_exporter.geo.road_builder import ROAD_COLUMNS, RoadOptions, road_metadata, road_scene
from ac_track_exporter.geo.route import build_route
from ac_track_exporter.scenespec import scene_document
from ac_track_exporter.validation import validate_document

FIXTURE = Path(__file__).parents[1] / "fixtures" / "synthetic_road.osm"


@pytest.fixture(scope="module")
def data():
    return load_osm(FIXTURE)


def build(data, ways, **opt):
    cl = centerline_from_route(build_route(data, ways))
    rep = Report()
    spec = road_scene(cl, RoadOptions(**opt), rep)
    doc = scene_document(spec, "test_road", rep)
    return cl, spec, doc, rep


def test_open_road_validates_without_errors(data):
    cl, spec, doc, rep = build(data, [101, 102, 103])
    report = validate_document(doc, road_metadata(cl, "test_road", "Test Road"), report=rep)
    assert not report.has_errors, report.format()
    names = {h.name for h in spec.helpers}
    assert {"AC_HOTLAP_START_0", "AC_AB_START_L", "AC_AB_START_R", "AC_AB_FINISH_L", "AC_AB_FINISH_R"} <= names
    assert not any(n.startswith("AC_TIME") for n in names)
    names = {m.name for m in spec.meshes}
    assert names == {"1ROAD_main", "1GRASS_verge_L", "2GRASS_verge_R", "1WALL_rail_L", "2WALL_rail_R"}


def test_surfaces_face_up_and_walls_face_road(data):
    cl, spec, doc, _ = build(data, [101, 102, 103])
    for node in doc.mesh_nodes():
        if "ROAD" in node.name or "GRASS" in node.name:
            assert all(v.normal[1] > 0.99 for v in node.vertices), node.name
    # first straight runs north (Blender +Y -> AC -Z); left rail is west (-X) and must face east (+X)
    left = next(n for n in doc.mesh_nodes() if n.name == "1WALL_rail_L")
    first = [v for v in left.vertices if v.position[2] > -100][:4]
    assert all(v.normal[0] > 0.99 for v in first)


def test_road_width_matches(data):
    cl, spec, _, _ = build(data, [101, 102, 103])
    road = next(m for m in spec.meshes if m.name == "1ROAD_main")
    a, b = road.positions[0], road.positions[ROAD_COLUMNS]
    assert ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5 == pytest.approx(cl.width_m)


def _rows(road):
    k = ROAD_COLUMNS + 1
    return [road.positions[i:i + k] for i in range(0, len(road.positions), k)]


def test_road_keeps_outline_heights_and_flat_section(data):
    cl, spec, _, _ = build(data, [101, 102, 103])
    road = next(m for m in spec.meshes if m.name == "1ROAD_main")
    verge_l = next(m for m in spec.meshes if m.name == "1GRASS_verge_L")
    rows = _rows(road)
    # every centerline section is still a rung, at its own height, flat across
    by_xy = {(round(r[0][0], 6), round(r[0][1], 6)): r for r in rows}
    edges = verge_l.positions[1::2]  # inner edge of the left verge = road left edge
    for p, edge in zip(cl.points, edges, strict=True):
        row = by_xy[(round(edge[0], 6), round(edge[1], 6))]
        assert all(v[2] == pytest.approx(p[2], abs=1e-9) for v in row)
    for row in rows:
        assert max(v[2] for v in row) - min(v[2] for v in row) < 1e-9


def test_hairpin_is_subdivided_and_straights_are_not(data):
    cl = centerline_from_route(build_route(data, [101, 102, 103]))
    wide = RoadOptions(widths_m=(20.0,) * len(cl.points))  # edge swings 0.33 m per 2 m on R = 60 m
    rows = _rows(road_scene(cl, wide).meshes[0])
    assert len(rows) > len(cl.points)  # the arc gets extra sub-sections
    straight = rows[:150]  # the first 300 m lie on the 400 m straight
    gaps = [math.dist(a[2][:2], b[2][:2]) for a, b in zip(straight, straight[1:], strict=False)]
    assert min(gaps) > 1.9  # no extra rows on the straight (2 m spacing)


def test_start_helper_points_along_road(data):
    _, spec, _, _ = build(data, [101, 102, 103])
    start = next(h for h in spec.helpers if h.name == "AC_START_0")
    # first straight runs north = local +Y; ~4e-5 rad is the grid convergence of the local TM frame
    assert start.rotation_z == pytest.approx(0.0, abs=1e-3)


def test_closed_loop_has_hotlap(data):
    cl = centerline_from_route(build_route(data, [200], width_override=8.0))
    spec = road_scene(cl)
    names = {h.name for h in spec.helpers}
    assert "AC_HOTLAP_START_0" in names and "AC_TIME_1_L" not in names


def test_no_walls_option(data):
    _, spec, _, rep = build(data, [101, 102, 103], walls=False)
    assert not any("WALL" in m.name for m in spec.meshes) and "ROAD_NO_WALLS" in rep.codes()


def test_variable_width_is_applied_at_each_cross_section(data):
    cl = centerline_from_route(build_route(data, [101, 102, 103]))
    widths = tuple(4.0 if i < len(cl.points) // 2 else 6.5 for i in range(len(cl.points)))
    road = road_scene(cl, RoadOptions(widths_m=widths)).meshes[0]
    rows = _rows(road)
    assert len(rows) == len(widths)  # narrow road on R = 60 m: no sub-sections needed
    for (a, *_, b), width in zip(rows, widths, strict=True):
        assert ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5 == pytest.approx(width)


def test_invalid_width_profile_is_rejected(data):
    cl = centerline_from_route(build_route(data, [101, 102, 103]))
    with pytest.raises(ValueError, match="road widths"):
        road_scene(cl, RoadOptions(widths_m=(4.0,)))


def test_metadata_carries_osm_attribution(data):
    cl = centerline_from_route(build_route(data, [101, 102, 103]))
    meta = road_metadata(cl, "x", "X")
    assert "OpenStreetMap" in meta.description and meta.run == "A to B"


def test_ab_gates_sit_outside_the_actual_road_width(data):
    cl = centerline_from_route(build_route(data, [101, 102, 103]))
    widths = tuple(9.0 for _ in cl.points)
    spec = road_scene(cl, RoadOptions(widths_m=widths))
    gates = {h.name: h.location for h in spec.helpers if h.name.startswith("AC_AB_")}
    for gate in ("START", "FINISH"):
        left, right = gates[f"AC_AB_{gate}_L"], gates[f"AC_AB_{gate}_R"]
        assert math.dist(left[:2], right[:2]) == pytest.approx(9.0 + 2.0)
