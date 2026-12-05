import json
from pathlib import Path

import pytest

from ac_track_exporter.geo.osm import (
    OsmError,
    fetch_overpass,
    load_osm,
    overpass_query_for_ways,
    parse_osm_xml,
    parse_overpass_json,
)

FIXTURE = Path(__file__).parents[1] / "fixtures" / "synthetic_road.osm"


def test_load_fixture_xml():
    data = load_osm(FIXTURE)
    assert set(data.ways) == {101, 102, 103, 104, 200}
    assert data.ways[102].tags["width"] == "7"
    assert data.nodes[1000].lat == pytest.approx(45.0)


def test_inline_geometry_xml():
    xml = """<osm><way id="5"><nd ref="1" lat="45.0" lon="9.0"/><nd ref="2" lat="45.001" lon="9.0"/>
             <tag k="highway" v="tertiary"/></way></osm>"""
    data = parse_osm_xml(xml)
    assert data.ways[5].node_ids == [1, 2] and 2 in data.nodes


def test_overpass_json_with_nodes_and_geometry():
    doc = {
        "osm3s": {"timestamp_osm_base": "2026-01-01T00:00:00Z"},
        "elements": [
            {"type": "node", "id": 1, "lat": 45.0, "lon": 9.0},
            {
                "type": "way",
                "id": 7,
                "nodes": [1, 2],
                "geometry": [{"lat": 45.0, "lon": 9.0}, {"lat": 45.1, "lon": 9.0}],
                "tags": {"highway": "primary"},
            },
        ],
    }
    data = parse_overpass_json(json.dumps(doc))
    assert data.timestamp.startswith("2026") and data.nodes[2].lat == 45.1


@pytest.mark.parametrize(
    "text",
    [
        "<notosm/>",
        "<osm><node id='1' lat='95' lon='9'/></osm>",
        "<osm><node id='1' lat='x' lon='9'/></osm>",
        "<osm><unclosed>",
    ],
)
def test_invalid_xml(text):
    with pytest.raises(OsmError):
        parse_osm_xml(text)


def test_invalid_json():
    with pytest.raises(OsmError):
        parse_overpass_json('{"no_elements": 1}')


def test_overpass_query():
    q = overpass_query_for_ways([3, 1, 3])
    assert q == "[out:json][timeout:60];way(id:1,3);(._;>;);out body;"
    with pytest.raises(OsmError):
        overpass_query_for_ways([])


def test_fetch_uses_only_way_ids_and_generic_user_agent():
    seen = {}

    def fake_opener(req, timeout):
        seen["url"] = req.full_url
        seen["ua"] = req.get_header("User-agent")
        seen["body"] = req.data.decode()
        return b'{"elements": []}'

    raw = fetch_overpass([42], opener=fake_opener)
    assert raw == b'{"elements": []}'
    assert seen["url"].startswith("https://")
    assert seen["ua"].startswith("ac_track_exporter/")
    assert "42" in seen["body"] and "@" not in seen["ua"]


def test_fetch_refuses_plain_http():
    with pytest.raises(OsmError, match="https"):
        fetch_overpass([1], endpoint="http://example.org/api", opener=lambda r, t: b"")
