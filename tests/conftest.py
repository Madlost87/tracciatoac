"""Shared fixtures. Tests never touch a real Assetto Corsa installation."""

from __future__ import annotations

import pytest

from ac_track_exporter.core.model import DummyNode, Kn5Document, MeshNode, Texture, Vertex
from ac_track_exporter.kn5.presets import ks_per_pixel
from ac_track_exporter.track.images import solid_png


def make_triangle_doc() -> Kn5Document:
    """Smallest meaningful document: one textured triangle + one helper."""
    tex = Texture("t.png", solid_png(4, 4, (128, 128, 128, 255)))
    mat = ks_per_pixel("m", "t.png")
    verts = [
        Vertex((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0), (1.0, 0.0, 0.0)),
        Vertex((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (1.0, 0.0), (1.0, 0.0, 0.0)),
        Vertex((0.0, 0.0, -1.0), (0.0, 1.0, 0.0), (0.0, 1.0), (1.0, 0.0, 0.0)),
    ]
    mesh = MeshNode("1ROAD_tri", verts, [0, 1, 2], 0)
    root = DummyNode("root", children=[mesh, DummyNode("AC_START_0")])
    return Kn5Document(root=root, textures=[tex], materials=[mat])


@pytest.fixture
def triangle_doc() -> Kn5Document:
    return make_triangle_doc()
