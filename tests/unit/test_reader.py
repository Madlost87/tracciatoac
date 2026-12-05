"""Structural round-trip: writer output re-read by the independent reader.

Passing these tests does NOT prove the game can load the file."""

import struct

import pytest

from ac_track_exporter.kn5.reader import Kn5ReadError, parse_kn5
from ac_track_exporter.kn5.writer import write_kn5


def test_roundtrip_counts_names_and_tree(triangle_doc):
    parsed = parse_kn5(write_kn5(triangle_doc))
    assert parsed.version == 5 and parsed.extra is None
    assert [t.name for t in parsed.textures] == ["t.png"]
    assert parsed.textures[0].magic == b"\x89PNG"
    assert [m.name for m in parsed.materials] == ["m"]
    assert parsed.materials[0].textures == [("txDiffuse", 0, "t.png")]
    assert parsed.materials[0].properties["ksDiffuse"][0] == pytest.approx(0.4)
    tree = [(n.node_class, n.name, d) for n, d in parsed.walk()]
    assert tree == [(1, "root", 0), (2, "1ROAD_tri", 1), (1, "AC_START_0", 1)]
    mesh = parsed.root.children[0]
    assert (mesh.vertex_count, mesh.triangle_count, mesh.material_index) == (3, 1, 0)
    assert mesh.indices == [0, 1, 2]
    assert mesh.positions[2] == (0.0, 0.0, -1.0)
    assert (mesh.cast_shadows, mesh.visible, mesh.transparent, mesh.renderable) == (True, True, False, True)


def test_v6_extra_word_is_read(triangle_doc):
    data = bytearray(write_kn5(triangle_doc))
    v6 = bytes(data[:6]) + struct.pack("<ii", 6, 0) + bytes(data[10:])
    parsed = parse_kn5(v6)
    assert parsed.version == 6 and parsed.extra == 0
    assert parsed.root.children[0].name == "1ROAD_tri"


def test_bad_magic():
    with pytest.raises(Kn5ReadError, match="magic"):
        parse_kn5(b"xx6969" + b"\0" * 16)


def test_truncated(triangle_doc):
    data = write_kn5(triangle_doc)
    with pytest.raises(Kn5ReadError):
        parse_kn5(data[:-5])


def test_trailing_bytes(triangle_doc):
    with pytest.raises(Kn5ReadError, match="trailing"):
        parse_kn5(write_kn5(triangle_doc) + b"\0")


def test_encrypted_marker_refused(triangle_doc):
    with pytest.raises(Kn5ReadError, match="encryption"):
        parse_kn5(write_kn5(triangle_doc) + b"__AC_SHADERS_PATCH_KN5ENC_v1__")


def test_unknown_node_class(triangle_doc):
    data = bytearray(write_kn5(triangle_doc))
    root_offset = data.index(b"\x04\x00\x00\x00root") - 4
    data[root_offset:root_offset + 4] = struct.pack("<i", 9)
    with pytest.raises(Kn5ReadError, match="unknown node class 9"):
        parse_kn5(bytes(data))
