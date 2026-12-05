"""Pure-Python KN5 v5 writer.

Layout: docs/kn5-format.md. No ``bpy`` import, no I/O except
:func:`write_kn5_file`. The same document always produces the same bytes
(no timestamps, no dict-order dependence, no randomness).
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

from ..core.geometry import MAX_VERTICES_PER_MESH, bounding_sphere
from ..core.model import DummyNode, Kn5Document, Material, MeshNode, Node, Texture
from .binary import BinaryWriter
from .constants import MAGIC, SUPPORTED_WRITE_VERSIONS, NodeClass


class Kn5WriteError(ValueError):
    """The document cannot be serialized as a valid KN5."""


def _check_document(doc: Kn5Document) -> None:
    if doc.version not in SUPPORTED_WRITE_VERSIONS:
        raise Kn5WriteError(
            f"KN5 version {doc.version} is not supported for writing "
            f"(supported: {sorted(SUPPORTED_WRITE_VERSIONS)})"
        )
    tex_names = [t.name for t in doc.textures]
    if len(set(tex_names)) != len(tex_names):
        raise Kn5WriteError("duplicate texture names")
    mat_names = [m.name for m in doc.materials]
    if len(set(mat_names)) != len(mat_names):
        raise Kn5WriteError("duplicate material names")
    known_tex = set(tex_names)
    for mat in doc.materials:
        slots = [tm.slot for tm in mat.textures]
        if len(set(slots)) != len(slots):
            raise Kn5WriteError(f"material '{mat.name}': duplicate texture slots")
        for tm in mat.textures:
            if tm.texture_name not in known_tex:
                raise Kn5WriteError(
                    f"material '{mat.name}' references missing texture '{tm.texture_name}'"
                )
    for node, _ in doc.iter_nodes():
        if isinstance(node, MeshNode):
            _check_mesh(node, len(doc.materials))


def _check_mesh(node: MeshNode, material_count: int) -> None:
    if len(node.indices) % 3 != 0:
        raise Kn5WriteError(f"mesh '{node.name}': index count {len(node.indices)} not a multiple of 3")
    if len(node.vertices) > MAX_VERTICES_PER_MESH:
        raise Kn5WriteError(
            f"mesh '{node.name}': {len(node.vertices)} vertices exceed {MAX_VERTICES_PER_MESH}"
        )
    nv = len(node.vertices)
    for i in node.indices:
        if not 0 <= i < nv:
            raise Kn5WriteError(f"mesh '{node.name}': index {i} out of range (vertices={nv})")
    if not 0 <= node.material_index < material_count:
        raise Kn5WriteError(
            f"mesh '{node.name}': material index {node.material_index} out of range "
            f"(materials={material_count})"
        )


def _write_texture(w: BinaryWriter, tex: Texture) -> None:
    w.i32(1 if tex.active else 0)
    w.string(tex.name)
    w.blob(tex.data)


def _write_material(w: BinaryWriter, mat: Material) -> None:
    w.string(mat.name)
    w.string(mat.shader)
    w.u8(int(mat.blend_mode))
    w.bool8(mat.alpha_tested)
    w.i32(int(mat.depth_mode))
    w.count(len(mat.properties))
    for p in mat.properties:
        w.string(p.name)
        w.f32(p.value_a)
        w.f32_array(p.value_b)
        w.f32_array(p.value_c)
        w.f32_array(p.value_d)
    w.count(len(mat.textures))
    for tm in mat.textures:
        w.string(tm.sampler)
        w.i32(tm.slot)
        w.string(tm.texture_name)


def _write_node(w: BinaryWriter, node: Node) -> None:
    if isinstance(node, DummyNode):
        w.i32(int(NodeClass.DUMMY))
        w.string(node.name)
        w.count(len(node.children))
        w.bool8(node.active)
        if len(node.matrix) != 16:
            raise Kn5WriteError(f"dummy '{node.name}': matrix must have 16 floats")
        w.f32_array(node.matrix)
        for child in node.children:
            _write_node(w, child)
        return

    w.i32(int(NodeClass.MESH))
    w.string(node.name)
    w.count(0)  # mesh nodes never have children
    w.bool8(node.active)
    w.bool8(node.cast_shadows)
    w.bool8(node.visible)
    w.bool8(node.transparent)
    w.count(len(node.vertices))
    flat: list[float] = []
    for v in node.vertices:
        flat.extend(v.position)
        flat.extend(v.normal)
        flat.extend(v.uv)
        flat.extend(v.tangent)
    if len(flat) != 11 * len(node.vertices):
        raise Kn5WriteError(f"mesh '{node.name}': malformed vertex tuple sizes")
    w.f32_array(flat)
    w.count(len(node.indices))
    w.u16_array(node.indices)
    w.u32(node.material_index)
    w.u32(node.layer)
    w.f32(node.lod_in)
    w.f32(node.lod_out)
    center, radius = node.bounding_sphere or bounding_sphere([v.position for v in node.vertices])
    w.f32_array(center)
    w.f32(radius)
    w.bool8(node.renderable)


def write_kn5(doc: Kn5Document) -> bytes:
    """Serialize ``doc``; raises :class:`Kn5WriteError` or ``BinaryValueError``."""
    _check_document(doc)
    w = BinaryWriter()
    w.raw(MAGIC)
    w.i32(doc.version)
    w.count(len(doc.textures))
    for tex in doc.textures:
        _write_texture(w, tex)
    w.count(len(doc.materials))
    for mat in doc.materials:
        _write_material(w, mat)
    _write_node(w, doc.root)
    return w.getvalue()


def write_kn5_file(doc: Kn5Document, path: str | os.PathLike[str]) -> Path:
    """Serialize fully in memory, then atomically replace ``path``.

    A failed export never leaves a truncated KN5 behind (a broken file can
    crash the game, as noted in moppius' exporter).
    """
    data = write_kn5(doc)
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=target.name, suffix=".tmp", dir=target.parent)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        os.replace(tmp, target)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    return target
