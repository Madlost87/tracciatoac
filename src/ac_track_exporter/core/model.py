"""Blender-independent intermediate model.

Everything in this module is plain Python. The Blender adapter fills these
dataclasses; the KN5 writer, the validator and the track package builder only
ever see these types. Coordinates stored here are ALREADY in Assetto Corsa
space (Y up, see docs/coordinate-conversion.md) unless a field says otherwise.

Binary details of each field live in docs/kn5-format.md; the docstrings below
reference the section of that document instead of repeating it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum

Vec2 = tuple[float, float]
Vec3 = tuple[float, float, float]
Vec4 = tuple[float, float, float, float]

#: 4x4 matrix as 16 floats in the exact order they are serialized in a KN5
#: dummy node (DirectX row-vector convention, translation at indices 12..14).
#: See docs/kn5-format.md §6.2 and docs/coordinate-conversion.md.
Kn5Matrix = tuple[
    float, float, float, float,
    float, float, float, float,
    float, float, float, float,
    float, float, float, float,
]

IDENTITY_MATRIX: Kn5Matrix = (
    1.0, 0.0, 0.0, 0.0,
    0.0, 1.0, 0.0, 0.0,
    0.0, 0.0, 1.0, 0.0,
    0.0, 0.0, 0.0, 1.0,
)


class BlendMode(IntEnum):
    """Material alpha blend mode, serialized as uint8 (docs/kn5-format.md §4)."""

    OPAQUE = 0
    ALPHA_BLEND = 1
    ALPHA_TO_COVERAGE = 2


class DepthMode(IntEnum):
    """Material depth mode, serialized as int32 (docs/kn5-format.md §4)."""

    NORMAL = 0
    NO_WRITE = 1
    OFF = 2


@dataclass(frozen=True)
class Texture:
    """An embedded texture blob (docs/kn5-format.md §3).

    ``data`` is the complete encoded file (PNG or DDS), not raw pixels.
    ``name`` is what material texture mappings refer to.
    """

    name: str
    data: bytes
    active: bool = True


@dataclass(frozen=True)
class ShaderProperty:
    """A material shader variable. KN5 always stores all four value slots."""

    name: str
    value_a: float = 0.0
    value_b: Vec2 = (0.0, 0.0)
    value_c: Vec3 = (0.0, 0.0, 0.0)
    value_d: Vec4 = (0.0, 0.0, 0.0, 0.0)


@dataclass(frozen=True)
class TextureMapping:
    """Binds a shader sampler (e.g. ``txDiffuse``) to a texture by name."""

    sampler: str
    slot: int
    texture_name: str


@dataclass(frozen=True)
class Material:
    name: str
    shader: str = "ksPerPixel"
    blend_mode: BlendMode = BlendMode.OPAQUE
    alpha_tested: bool = False
    depth_mode: DepthMode = DepthMode.NORMAL
    properties: tuple[ShaderProperty, ...] = ()
    textures: tuple[TextureMapping, ...] = ()


@dataclass(frozen=True)
class Vertex:
    """One KN5 static-mesh vertex: 11 float32 = 44 bytes (docs/kn5-format.md §6.3)."""

    position: Vec3
    normal: Vec3
    uv: Vec2
    tangent: Vec3


@dataclass
class MeshNode:
    """Static mesh node (node class 2). Has no transform and no children.

    Vertex positions are expressed in the coordinate space of the parent node.
    ``indices`` is a flat triangle list; every value must fit in uint16.
    ``material_index`` indexes :attr:`Kn5Document.materials`.
    """

    name: str
    vertices: list[Vertex]
    indices: list[int]
    material_index: int
    active: bool = True
    cast_shadows: bool = True
    visible: bool = True
    transparent: bool = False
    renderable: bool = True
    layer: int = 0
    lod_in: float = 0.0
    lod_out: float = 0.0
    #: ``None`` means "compute from vertices at write time".
    bounding_sphere: tuple[Vec3, float] | None = None

    @property
    def triangle_count(self) -> int:
        return len(self.indices) // 3


@dataclass
class DummyNode:
    """Transform/grouping node (node class 1). Also used for AC_* helpers."""

    name: str
    matrix: Kn5Matrix = IDENTITY_MATRIX
    children: list[Node] = field(default_factory=list)
    active: bool = True


Node = DummyNode | MeshNode


@dataclass
class Kn5Document:
    """Complete content of one KN5 file."""

    root: DummyNode
    textures: list[Texture] = field(default_factory=list)
    materials: list[Material] = field(default_factory=list)
    version: int = 5

    def iter_nodes(self) -> list[tuple[Node, int]]:
        """Depth-first pre-order list of ``(node, depth)``; the write order."""
        out: list[tuple[Node, int]] = []

        def visit(node: Node, depth: int) -> None:
            out.append((node, depth))
            if isinstance(node, DummyNode):
                for child in node.children:
                    visit(child, depth + 1)

        visit(self.root, 0)
        return out

    def mesh_nodes(self) -> list[MeshNode]:
        return [n for n, _ in self.iter_nodes() if isinstance(n, MeshNode)]

    def dummy_nodes(self) -> list[DummyNode]:
        return [n for n, _ in self.iter_nodes() if isinstance(n, DummyNode)]


@dataclass
class TrackMetadata:
    """Data for ui/ui_track.json and folder naming (docs/track-folder-structure.md)."""

    slug: str
    name: str
    description: str = ""
    author: str = ""
    version: str = "0.1.0"
    country: str = ""
    city: str = ""
    length_m: int = 0
    width: str = ""
    pitboxes: int = 1
    run: str = "clockwise"
    tags: tuple[str, ...] = ("circuit", "original")
    url: str = ""
    year: int | None = None
    # WGS84 (lat, lon) in degrees; CSP/Sol use it for sun, moon and time zone.
    geotags: tuple[float, float] | None = None
