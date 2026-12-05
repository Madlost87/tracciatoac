from pathlib import Path

import pytest

from ac_track_exporter.core.diagnostics import Report
from ac_track_exporter.geo.osm import OsmError, OsmWay, load_osm
from ac_track_exporter.geo.route import build_route, way_width

FIXTURE = Path(__file__).parents[1] / "fixtures" / "synthetic_road.osm"


@pytest.fixture(scope="module")
def data():
    return load_osm(FIXTURE)


def test_chains_unordered_and_reversed_ways(data):
    r = build_route(data, [103, 101, 102])
    assert r.node_ids[0] == 1000 and r.node_ids[-1] == 1205  # starts at the lowest free end
    assert r.node_ids[:5] == [1000, 1001, 1002, 1003, 1004]
    assert 1106 in r.node_ids and len(r.node_ids) == len(set(r.node_ids))
    assert not r.closed


def test_reverse(data):
    r = build_route(data, [101, 102, 103], reverse=True)
    assert r.node_ids[0] == 1205 and r.node_ids[-1] == 1000


def test_trim_with_start_and_end_nodes(data):
    r = build_route(data, [101, 102, 103], start_node=1202, end_node=1002)
    assert r.node_ids[0] == 1202 and r.node_ids[-1] == 1002  # direction follows start -> end


def test_node_not_on_route(data):
    with pytest.raises(OsmError, match="not on the selected road"):
        build_route(data, [101], start_node=1300)


def test_branch_is_an_error(data):
    with pytest.raises(OsmError, match="branch|continuous"):
        build_route(data, [101, 102, 104])


def test_gap_is_an_error(data):
    with pytest.raises(OsmError, match="continuous"):
        build_route(data, [101, 103])


def test_missing_way(data):
    with pytest.raises(OsmError, match="not in the OSM file"):
        build_route(data, [999])


def test_closed_loop(data):
    r = build_route(data, [200])
    assert r.closed and r.node_ids == [2000, 2001, 2002, 2003]
    assert r.width_m == 4.0 and "default" in r.width_source


def test_width_from_tags_and_override(data):
    rep = Report()
    r = build_route(data, [101, 102, 103], report=rep)
    assert r.width_m == 7.0 and "OSM_WIDTH_VARIES" in rep.codes()
    assert build_route(data, [101], width_override=8.5).width_m == 8.5


@pytest.mark.parametrize(
    "tags,expected",
    [({"width": "6.5"}, 6.5), ({"width": "7,5 m"}, 7.5), ({"lanes": "2"}, 6.5), ({"width": "wide"}, None), ({}, None)],
)
def test_way_width(tags, expected):
    assert way_width(OsmWay(1, [1, 2], tags))[0] == expected
