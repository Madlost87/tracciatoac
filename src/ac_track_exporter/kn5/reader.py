"""Diagnostic KN5 reader.

Purpose: structural round-trip verification of files WE produce, and
inspection of user-owned files. It is written independently from the writer
(its own field-by-field walk, no shared serialization helpers beyond the
primitive decoder) so that a symmetric bug in both is less likely.

It reads v5 and v6, static and skinned meshes. It refuses files carrying the
CSP encryption marker and never attempts decryption (docs/licensing.md).

Passing this reader does NOT mean the game will load the file.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .binary import BinaryReader, BinaryReadError
from .constants import (
    CSP_ENCRYPTION_MARKER,
    MAGIC,
    SANITY_MAX_COUNT,
    SUPPORTED_READ_VERSIONS,
    NodeClass,
)


class Kn5ReadError(ValueError):
    pass


@dataclass
class ParsedTexture:
    name: str
    active: int
    size: int
    magic: bytes


@dataclass
class ParsedMaterial:
    name: str
    shader: str
    blend_mode: int
    alpha_tested: bool
    depth_mode: int
    properties: dict[str, tuple[float, ...]]
    textures: list[tuple[str, int, str]]


@dataclass
class ParsedNode:
    node_class: int
    name: str
    active: bool
    children: list[ParsedNode] = field(default_factory=list)
    matrix: list[float] | None = None
    cast_shadows: bool | None = None
    visible: bool | None = None
    transparent: bool | None = None
    renderable: bool | None = None
    vertex_count: int = 0
    index_count: int = 0
    positions: list[tuple[float, float, float]] = field(default_factory=list)
    vertex_floats: list[float] = field(default_factory=list)
    indices: list[int] = field(default_factory=list)
    material_index: int | None = None
    layer: int | None = None
    lod_in: float | None = None
    lod_out: float | None = None
    sphere_center: tuple[float, float, float] | None = None
    sphere_radius: float | None = None
    bone_count: int = 0

    @property
    def triangle_count(self) -> int:
        return self.index_count // 3


@dataclass
class ParsedKn5:
    version: int
    extra: int | None
    textures: list[ParsedTexture]
    materials: list[ParsedMaterial]
    root: ParsedNode
    size: int

    def walk(self) -> list[tuple[ParsedNode, int]]:
        out: list[tuple[ParsedNode, int]] = []

        def visit(n: ParsedNode, depth: int) -> None:
            out.append((n, depth))
            for c in n.children:
                visit(c, depth + 1)

        visit(self.root, 0)
        return out

    def summary(self) -> dict[str, object]:
        nodes = self.walk()
        meshes = [n for n, _ in nodes if n.node_class != NodeClass.DUMMY]
        return {
            "version": self.version,
            "size_bytes": self.size,
            "textures": [t.name for t in self.textures],
            "materials": [m.name for m in self.materials],
            "node_count": len(nodes),
            "mesh_count": len(meshes),
            "vertex_count": sum(n.vertex_count for n in meshes),
            "triangle_count": sum(n.triangle_count for n in meshes),
            "tree": [("  " * d) + f"{_CLASS_NAMES.get(n.node_class, '?')} {n.name}" for n, d in nodes],
        }


_CLASS_NAMES = {1: "dummy", 2: "mesh", 3: "skinned"}


def _count(r: BinaryReader, what: str) -> int:
    n = r.i32()
    if n < 0 or n > SANITY_MAX_COUNT:
        raise Kn5ReadError(f"implausible {what} count {n} at offset {r.offset - 4}")
    return n


def _read_node(r: BinaryReader, keep_geometry: bool, depth: int) -> ParsedNode:
    if depth > 256:
        raise Kn5ReadError("node tree deeper than 256 levels")
    start = r.offset
    cls = r.i32()
    name = r.string()
    nchild = _count(r, "child")
    active = r.bool8()
    node = ParsedNode(node_class=cls, name=name, active=active)
    if cls == NodeClass.DUMMY:
        node.matrix = r.f32_array(16)
    elif cls in (NodeClass.MESH, NodeClass.SKINNED_MESH):
        node.cast_shadows = r.bool8()
        node.visible = r.bool8()
        node.transparent = r.bool8()
        if cls == NodeClass.SKINNED_MESH:
            node.bone_count = _count(r, "bone")
            for _ in range(node.bone_count):
                r.string()
                r.skip(64)
        node.vertex_count = _count(r, "vertex")
        if cls == NodeClass.MESH:
            floats = r.f32_array(11 * node.vertex_count)
            if keep_geometry:
                node.vertex_floats = floats
                node.positions = [
                    (floats[i], floats[i + 1], floats[i + 2]) for i in range(0, len(floats), 11)
                ]
        else:
            # 11 floats + 4 weights (f32) + 4 bone indices (f32): actools/semiloker.
            r.skip(4 * 19 * node.vertex_count)
        node.index_count = _count(r, "index")
        idx = r.u16_array(node.index_count)
        if keep_geometry:
            node.indices = idx
        node.material_index = r.u32()
        node.layer = r.u32()
        if cls == NodeClass.MESH:
            node.lod_in = r.f32()
            node.lod_out = r.f32()
            c = r.f32_array(3)
            node.sphere_center = (c[0], c[1], c[2])
            node.sphere_radius = r.f32()
            node.renderable = r.bool8()
        else:
            r.skip(8)  # "MisteryBytes" in actools; semantics unknown.
        if nchild != 0:
            raise Kn5ReadError(f"mesh node '{name}' declares {nchild} children")
    else:
        raise Kn5ReadError(f"unknown node class {cls} at offset {start}")
    for _ in range(nchild):
        node.children.append(_read_node(r, keep_geometry, depth + 1))
    return node


def parse_kn5(data: bytes, keep_geometry: bool = True) -> ParsedKn5:
    if CSP_ENCRYPTION_MARKER in data[-256:]:
        raise Kn5ReadError("file carries the CSP encryption marker; refusing to inspect it")
    r = BinaryReader(data)
    try:
        if r.raw(6) != MAGIC:
            raise Kn5ReadError("not a KN5 file (bad magic)")
        version = r.i32()
        if version not in SUPPORTED_READ_VERSIONS:
            raise Kn5ReadError(f"unsupported KN5 version {version}")
        extra = r.i32() if version > 5 else None

        textures: list[ParsedTexture] = []
        for _ in range(_count(r, "texture")):
            active = r.i32()
            name = r.string()
            size = _count(r, "texture byte")
            blob = r.raw(size)
            textures.append(ParsedTexture(name, active, size, blob[:4]))

        materials: list[ParsedMaterial] = []
        for _ in range(_count(r, "material")):
            mname = r.string()
            shader = r.string()
            blend = r.u8()
            tested = r.bool8()
            depth = r.i32()
            props: dict[str, tuple[float, ...]] = {}
            for _ in range(_count(r, "shader property")):
                pname = r.string()
                props[pname] = tuple(r.f32_array(10))
            maps: list[tuple[str, int, str]] = []
            for _ in range(_count(r, "texture mapping")):
                sampler = r.string()
                slot = r.i32()
                maps.append((sampler, slot, r.string()))
            materials.append(ParsedMaterial(mname, shader, blend, tested, depth, props, maps))

        root = _read_node(r, keep_geometry, 0)
    except BinaryReadError as exc:
        raise Kn5ReadError(str(exc)) from exc
    if r.remaining:
        raise Kn5ReadError(f"{r.remaining} trailing bytes after node tree")
    return ParsedKn5(version, extra, textures, materials, root, len(data))


def parse_kn5_file(path: str | Path, keep_geometry: bool = True) -> ParsedKn5:
    return parse_kn5(Path(path).read_bytes(), keep_geometry)
