"""KN5 writer tests. The expected byte streams are built here field by field
from docs/kn5-format.md, independently of the writer implementation."""

import struct

import pytest

from ac_track_exporter.core.model import (
    BlendMode,
    DepthMode,
    DummyNode,
    Kn5Document,
    Material,
    MeshNode,
    ShaderProperty,
    Texture,
    TextureMapping,
    Vertex,
)
from ac_track_exporter.kn5.binary import BinaryValueError
from ac_track_exporter.kn5.writer import Kn5WriteError, write_kn5


def s(text: str) -> bytes:
    b = text.encode("utf-8")
    return struct.pack("<i", len(b)) + b


IDENT = struct.pack("<16f", 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1)


def test_empty_document_header_and_root():
    doc = Kn5Document(root=DummyNode("root"))
    expected = (
        b"sc6969" + struct.pack("<i", 5)
        + struct.pack("<i", 0)  # textures
        + struct.pack("<i", 0)  # materials
        + struct.pack("<i", 1) + s("root") + struct.pack("<i", 0) + b"\x01" + IDENT
    )
    assert write_kn5(doc) == expected


def test_texture_section():
    doc = Kn5Document(root=DummyNode("r"), textures=[Texture("a.png", b"\x89PNGxx")])
    data = write_kn5(doc)
    body = data[10:]
    count, active = struct.pack("<i", 1), struct.pack("<i", 1)
    assert body.startswith(count + active + s("a.png") + struct.pack("<i", 6) + b"\x89PNGxx")


def test_material_section_layout():
    mat = Material(
        name="m",
        shader="ksPerPixel",
        blend_mode=BlendMode.ALPHA_BLEND,
        alpha_tested=True,
        depth_mode=DepthMode.NO_WRITE,
        properties=(ShaderProperty("ksDiffuse", 0.5, (1, 2), (3, 4, 5), (6, 7, 8, 9)),),
        textures=(TextureMapping("txDiffuse", 0, "a.png"),),
    )
    doc = Kn5Document(root=DummyNode("r"), textures=[Texture("a.png", b"\x89PNG")], materials=[mat])
    expected_mat = (
        struct.pack("<i", 1)
        + s("m") + s("ksPerPixel")
        + b"\x01"  # blend mode u8
        + b"\x01"  # alpha tested bool
        + struct.pack("<i", 1)  # depth mode int32 (NOT a byte)
        + struct.pack("<i", 1) + s("ksDiffuse") + struct.pack("<10f", 0.5, 1, 2, 3, 4, 5, 6, 7, 8, 9)
        + struct.pack("<i", 1) + s("txDiffuse") + struct.pack("<i", 0) + s("a.png")
    )
    assert expected_mat in write_kn5(doc)


def test_mesh_node_layout():
    v = Vertex((1, 2, 3), (0, 1, 0), (0.25, 0.75), (1, 0, 0))
    mesh = MeshNode("1ROAD_x", [v, v, v], [0, 1, 2], 0, layer=3, lod_in=1.0, lod_out=500.0,
                    bounding_sphere=((1, 2, 3), 0.0))
    doc = Kn5Document(root=DummyNode("r", children=[mesh]), materials=[Material("m")])
    expected_mesh = (
        struct.pack("<i", 2) + s("1ROAD_x") + struct.pack("<i", 0) + b"\x01"
        + b"\x01\x01\x00"  # castShadows, visible, transparent
        + struct.pack("<i", 3) + struct.pack("<11f", 1, 2, 3, 0, 1, 0, 0.25, 0.75, 1, 0, 0) * 3
        + struct.pack("<i", 3) + struct.pack("<3H", 0, 1, 2)
        + struct.pack("<I", 0)  # material id
        + struct.pack("<I", 3)  # layer
        + struct.pack("<2f", 1.0, 500.0)
        + struct.pack("<4f", 1, 2, 3, 0)
        + b"\x01"  # renderable
    )
    data = write_kn5(doc)
    assert data.endswith(expected_mesh)
    # root declares one child
    assert struct.pack("<i", 1) + s("r") + struct.pack("<i", 1) + b"\x01" + IDENT + expected_mesh in data


def test_bounding_sphere_computed_when_absent():
    verts = [Vertex((x, 0, 0), (0, 1, 0), (0, 0), (1, 0, 0)) for x in (-2.0, 2.0, 0.0)]
    doc = Kn5Document(root=DummyNode("r", children=[MeshNode("m", verts, [0, 1, 2], 0)]),
                      materials=[Material("m")])
    data = write_kn5(doc)
    assert data[-17:-1] == struct.pack("<4f", 0, 0, 0, 2)


def test_deterministic(triangle_doc):
    assert write_kn5(triangle_doc) == write_kn5(triangle_doc)


@pytest.mark.parametrize("version", [4, 6, 7])
def test_unsupported_versions_rejected(version):
    with pytest.raises(Kn5WriteError):
        write_kn5(Kn5Document(root=DummyNode("r"), version=version))


def test_index_out_of_range_rejected(triangle_doc):
    triangle_doc.mesh_nodes()[0].indices = [0, 1, 3]
    with pytest.raises(Kn5WriteError, match="out of range"):
        write_kn5(triangle_doc)


def test_index_count_not_multiple_of_three(triangle_doc):
    triangle_doc.mesh_nodes()[0].indices = [0, 1]
    with pytest.raises(Kn5WriteError, match="multiple of 3"):
        write_kn5(triangle_doc)


def test_material_index_out_of_range(triangle_doc):
    triangle_doc.mesh_nodes()[0].material_index = 5
    with pytest.raises(Kn5WriteError, match="material index"):
        write_kn5(triangle_doc)


def test_missing_texture_reference(triangle_doc):
    triangle_doc.textures.clear()
    with pytest.raises(Kn5WriteError, match="missing texture"):
        write_kn5(triangle_doc)


def test_duplicate_material_names(triangle_doc):
    triangle_doc.materials.append(triangle_doc.materials[0])
    with pytest.raises(Kn5WriteError, match="duplicate material"):
        write_kn5(triangle_doc)


def test_too_many_vertices():
    v = Vertex((0, 0, 0), (0, 1, 0), (0, 0), (1, 0, 0))
    mesh = MeshNode("m", [v] * 65537, [0, 1, 2], 0)
    with pytest.raises(Kn5WriteError, match="exceed"):
        write_kn5(Kn5Document(root=DummyNode("r", children=[mesh]), materials=[Material("m")]))


def test_nan_vertex_rejected(triangle_doc):
    m = triangle_doc.mesh_nodes()[0]
    m.vertices[0] = Vertex((float("nan"), 0, 0), (0, 1, 0), (0, 0), (1, 0, 0))
    with pytest.raises(BinaryValueError):
        write_kn5(triangle_doc)
