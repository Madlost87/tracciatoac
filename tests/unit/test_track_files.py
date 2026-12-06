import json

import pytest

from ac_track_exporter.core.model import TrackMetadata
from ac_track_exporter.track import images
from ac_track_exporter.track.surfaces import (
    DEFAULT_SURFACES,
    SurfaceDef,
    parse_physics_name,
    render_surfaces_ini,
    surfaces_for_keys,
)
from ac_track_exporter.track.ui import build_ui_track


@pytest.mark.parametrize(
    "name,key",
    [
        ("1ROAD", "ROAD"),
        ("1ROAD_main", "ROAD"),
        ("12KERB_left_SUB0", "KERB"),
        ("1PITS-ZONE_a", "PITS-ZONE"),
        ("road", None),
        ("AC_START_0", None),
        ("1_ROAD", None),
    ],
)
def test_parse_physics_name(name, key):
    p = parse_physics_name(name)
    assert (p.key if p else None) == key


def test_surfaces_ini_render():
    text = render_surfaces_ini([DEFAULT_SURFACES["ROAD"], DEFAULT_SURFACES["GRASS"]])
    lines = text.splitlines()
    assert lines[0] == "[SURFACE_0]" and lines[1] == "KEY=ROAD" and "FRICTION=0.98" in lines
    assert "[SURFACE_1]" in lines and "IS_VALID_TRACK=0" in lines
    assert text.endswith("\n")


def test_wall_never_rendered():
    assert [s.key for s in surfaces_for_keys({"ROAD", "WALL"})] == ["ROAD"]
    with pytest.raises(ValueError):
        render_surfaces_ini([SurfaceDef("WALL")])


def test_unknown_key_needs_custom_definition():
    with pytest.raises(KeyError):
        surfaces_for_keys({"PINKTARMAC"})
    custom = {"PINKTARMAC": SurfaceDef("PINKTARMAC", friction=0.9)}
    assert surfaces_for_keys({"PINKTARMAC"}, custom)[0].friction == 0.9


def test_ui_track_fields_are_strings_where_ac_expects_strings():
    data = build_ui_track(TrackMetadata(slug="x", name="X", length_m=377, pitboxes=2))
    assert data["length"] == "377" and data["pitboxes"] == "2"
    json.dumps(data)


def test_png_encoder_header_and_placeholder_tag():
    png = images.solid_png(3, 2, (1, 2, 3, 255))
    assert images.png_size(png) == (3, 2)
    assert images.is_placeholder_png(png)
    assert not images.is_placeholder_png(images.encode_png_rgba(1, 1, [(0, 0, 0, 255)]))


def test_png_decodes_with_zlib():
    import struct
    import zlib

    png = images.encode_png_rgba(2, 1, [(10, 20, 30, 255), (40, 50, 60, 128)])
    idat_pos = png.index(b"IDAT")
    length = struct.unpack(">I", png[idat_pos - 4:idat_pos])[0]
    raw = zlib.decompress(png[idat_pos + 4:idat_pos + 4 + length])
    assert raw == bytes([0, 10, 20, 30, 255, 40, 50, 60, 128])


def test_rasterize_fills_triangle():
    tri = ((0.0, 0.0, 0.0), (10.0, 0.0, 0.0), (0.0, 0.0, -10.0))
    w, h, px = images.rasterize_top_down([tri], 32, (255, 255, 255, 255), (0, 0, 0, 0), margin=0)
    filled = sum(1 for p in px if p[3] == 255)
    assert w == h == 32 and 400 < filled < 600  # about half of 32*32


def test_rasterize_is_north_up_east_right():
    # AC space: north is -Z. A triangle in the north-east corner must land top-right.
    ne = ((90.0, 0.0, -90.0), (100.0, 0.0, -90.0), (100.0, 0.0, -100.0))
    sw = ((0.0, 0.0, 0.0), (10.0, 0.0, 0.0), (0.0, 0.0, -10.0))
    w, h, px = images.rasterize_top_down([ne, sw], 100, (255, 255, 255, 255), (0, 0, 0, 0), margin=0)
    filled = [(i % w, i // w) for i, p in enumerate(px) if p[3]]
    top_right = [p for p in filled if p[0] > w / 2 and p[1] < h / 2]
    bottom_left = [p for p in filled if p[0] < w / 2 and p[1] > h / 2]
    assert top_right and bottom_left and len(top_right) + len(bottom_left) == len(filled)


def test_ui_track_geotags_kunos_format():
    data = build_ui_track(TrackMetadata(slug="x", name="X", geotags=(45.48608465, 11.0828582)))
    assert data["geotags"] == ["45.486085 N", "11.082858 E"]
    south_west = build_ui_track(TrackMetadata(slug="x", name="X", geotags=(-33.9, -70.6)))
    assert south_west["geotags"] == ["33.900000 S", "70.600000 W"]
    assert "geotags" not in build_ui_track(TrackMetadata(slug="x", name="X"))
