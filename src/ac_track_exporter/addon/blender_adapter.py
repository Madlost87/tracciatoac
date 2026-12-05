"""Blender scene -> intermediate model. The ONLY module that reads scene data via bpy.

Non-destructive by construction: meshes are read from temporary copies made
with ``bpy.data.meshes.new_from_object`` on the evaluated object (modifiers
applied), triangulated with bmesh on that copy, and removed in ``finally``.
The user's objects, meshes and materials are never written to.

Targets Blender 4.2+ (``Mesh.corner_normals`` exists since 4.1); verified
headless on the Blender version recorded in docs/testing-strategy.md.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import bmesh
import bpy

from ..core.config import ProjectConfig
from ..core.coords import blender_matrix_to_kn5
from ..core.diagnostics import Report
from ..core.geometry import Corner, MeshSource, bake_mesh
from ..core.model import DummyNode, Kn5Document, Material, ShaderProperty, Texture, TrackMetadata
from ..kn5.presets import ks_per_pixel

PNG_MAGIC = b"\x89PNG"
DDS_MAGIC = b"DDS "
IGNORE_PREFIX = "__"


@dataclass
class CollectResult:
    document: Kn5Document
    report: Report


def _matrix_rows(m: Any) -> tuple[tuple[float, ...], ...]:
    return tuple(tuple(float(m[r][c]) for c in range(4)) for r in range(4))


def _exportable(obj: Any) -> bool:
    return not obj.name.startswith(IGNORE_PREFIX) and obj.visible_get()


# --------------------------------------------------------------------------- textures


def _image_node(mat: Any) -> Any | None:
    """Image node feeding Principled 'Base Color', else the first image node."""
    tree = getattr(mat, "node_tree", None)
    if tree is None:
        return None
    for node in tree.nodes:
        if node.type == "BSDF_PRINCIPLED":
            sock = node.inputs.get("Base Color")
            if sock is not None and sock.is_linked:
                src = sock.links[0].from_node
                if src.type == "TEX_IMAGE" and src.image is not None:
                    return src
    for node in tree.nodes:
        if node.type == "TEX_IMAGE" and node.image is not None:
            return node
    return None


def _image_bytes(image: Any, report: Report) -> bytes | None:
    if image.packed_file is not None:
        data = bytes(image.packed_file.data)
    else:
        path = Path(bpy.path.abspath(image.filepath)) if image.filepath else None
        if path is None or not path.is_file():
            report.error(
                "TEX_SOURCE",
                "image has no file on disk and is not packed; save it as PNG first",
                image.name,
            )
            return None
        data = path.read_bytes()
    if data[:4] not in (PNG_MAGIC, DDS_MAGIC):
        report.error("TEX_FORMAT", "only PNG and DDS images can be embedded in the MVP", image.name)
        return None
    return data


def _texture_name(image: Any, data: bytes) -> str:
    ext = ".dds" if data[:4] == DDS_MAGIC else ".png"
    base = image.name
    return base if base.lower().endswith(ext) else base + ext


def _material_overrides(mat: Material, override: dict[str, Any] | None) -> Material:
    if not override:
        return mat
    props = {p.name: p for p in mat.properties}
    for name, value in override.get("properties", {}).items():
        if isinstance(value, (int, float)):
            props[name] = ShaderProperty(name, value_a=float(value))
        elif isinstance(value, list) and len(value) in (2, 3, 4):
            slot = {2: "value_b", 3: "value_c", 4: "value_d"}[len(value)]
            props[name] = ShaderProperty(name, **{slot: tuple(float(v) for v in value)})
        else:
            raise ValueError(f"material '{mat.name}': bad value for property '{name}'")
    return Material(
        name=mat.name,
        shader=str(override.get("shader", mat.shader)),
        blend_mode=mat.blend_mode,
        alpha_tested=mat.alpha_tested,
        depth_mode=mat.depth_mode,
        properties=tuple(props[k] for k in sorted(props)),
        textures=mat.textures,
    )


# --------------------------------------------------------------------------- meshes


def _mesh_source(obj: Any, depsgraph: Any, report: Report) -> MeshSource | None:
    obj_eval = obj.evaluated_get(depsgraph)
    tmp = bpy.data.meshes.new_from_object(obj_eval, preserve_all_data_layers=True, depsgraph=depsgraph)
    try:
        bm = bmesh.new()
        try:
            bm.from_mesh(tmp)
            bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="BEAUTY")
            bm.to_mesh(tmp)
        finally:
            bm.free()
        if not tmp.polygons:
            report.error("MESH_EMPTY", "mesh has no faces after modifiers", obj.name)
            return None
        # Copy the UVs out before calc_tangents(): it reallocates the corner data, and a UV
        # layer reference taken earlier then reads freed memory (in practice the new tangents),
        # which exported every UV as the first two tangent components.
        uv_layer = tmp.uv_layers.active
        has_uv = uv_layer is not None
        uvs: list[float] = []
        if has_uv:
            uv_name = uv_layer.name
            uvs = [0.0] * (2 * len(tmp.loops))
            uv_layer.uv.foreach_get("vector", uvs)
            tmp.calc_tangents(uvmap=uv_name)
        tmp.calc_loop_triangles()
        positions = [tuple(v.co) for v in tmp.vertices]
        normals = tmp.corner_normals
        corners = []
        for li, loop in enumerate(tmp.loops):
            uv = (uvs[2 * li], uvs[2 * li + 1]) if has_uv else None
            tan = tuple(loop.tangent) if has_uv else None
            corners.append(Corner(loop.vertex_index, tuple(normals[li].vector), uv, tan))
        triangles = [tuple(t.loops) for t in tmp.loop_triangles]
        slots = [t.material_index for t in tmp.loop_triangles]
        slot_materials = [s.material.name if s.material else None for s in obj.material_slots]
        if not slot_materials:
            report.error("MAT_NONE", "object has no material", obj.name)
            return None
        return MeshSource(
            name=obj.name,
            world_matrix=_matrix_rows(obj.matrix_world),
            positions=positions,
            corners=corners,
            triangles=triangles,
            triangle_slots=slots,
            slot_materials=slot_materials,
            has_uv=has_uv,
        )
    finally:
        bpy.data.meshes.remove(tmp)


# --------------------------------------------------------------------------- scene


def scene_checks(scene: Any, report: Report) -> None:
    us = scene.unit_settings
    if us.system != "METRIC":
        report.warning("UNIT_SYSTEM", f"scene unit system is {us.system}; 1 Blender unit is exported as 1 m")
    if abs(us.scale_length - 1.0) > 1e-6:
        report.warning(
            "UNIT_SCALE",
            f"unit scale is {us.scale_length}; geometry is exported in Blender units as metres",
        )


def collect_document(context: Any, meta: TrackMetadata, config: ProjectConfig | None = None) -> CollectResult:
    report = Report()
    scene = context.scene
    scene_checks(scene, report)
    depsgraph = context.evaluated_depsgraph_get()

    objects = sorted(scene.objects, key=lambda o: o.name)
    mesh_objs, helper_objs = [], []
    for obj in objects:
        if not _exportable(obj):
            continue
        if obj.name.startswith("AC_"):
            if obj.type != "EMPTY":
                report.error("HELPER_IS_MESH", "AC_* helpers must be empties", obj.name)
            else:
                helper_objs.append(obj)
        elif obj.type == "MESH":
            mesh_objs.append(obj)
        elif obj.type in ("CURVE", "SURFACE", "META", "FONT"):
            report.warning("OBJ_UNSUPPORTED", f"{obj.type} objects are not exported; convert to mesh", obj.name)

    # materials actually used, in name order (deterministic)
    used: dict[str, Any] = {}
    for obj in mesh_objs:
        for slot in obj.material_slots:
            if slot.material is not None:
                used[slot.material.name] = slot.material
    textures: dict[str, Texture] = {}
    materials: list[Material] = []
    overrides = config.materials if config else {}
    for name in sorted(used):
        bmat = used[name]
        node = _image_node(bmat)
        tex_name = None
        if node is None:
            report.warning("MAT_NO_TEXTURE", "no image texture found; exported untextured", name)
        else:
            data = _image_bytes(node.image, report)
            if data is not None:
                tex_name = _texture_name(node.image, data)
                textures.setdefault(tex_name, Texture(tex_name, data))
        materials.append(_material_overrides(ks_per_pixel(name, tex_name), overrides.get(name)))
    lookup = {m.name: i for i, m in enumerate(materials)}

    root = DummyNode(name=meta.slug)
    for obj in mesh_objs:
        src = _mesh_source(obj, depsgraph, report)
        if src is not None:
            root.children.extend(bake_mesh(src, lookup, report))
    for obj in helper_objs:
        try:
            matrix = blender_matrix_to_kn5(_matrix_rows(obj.matrix_world))
        except ValueError as exc:
            report.error("HELPER_MATRIX", str(exc), obj.name)
            continue
        root.children.append(DummyNode(obj.name, matrix))
    doc = Kn5Document(root=root, textures=[textures[k] for k in sorted(textures)], materials=materials)
    return CollectResult(doc, report)
