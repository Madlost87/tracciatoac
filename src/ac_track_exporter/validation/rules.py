"""Blender-independent validation of a KN5 document + track metadata.

Rule codes and rationale: docs/validation-rules.md. Checks that need Blender
data (unit scale, modifiers, image sources) are emitted by the adapter into
the same :class:`Report` with the same code scheme.
"""

from __future__ import annotations

import math
import re
from collections import Counter

from ..core.diagnostics import Report
from ..core.geometry import MAX_VERTICES_PER_MESH
from ..core.model import DummyNode, Kn5Document, MeshNode, TrackMetadata
from ..track.images import png_size
from ..track.package import is_valid_slug
from ..track.surfaces import DEFAULT_SURFACES, WALL_KEY, SurfaceDef, parse_physics_name

#: Helper names recognised by the validator. Unknown ``AC_*`` names produce a
#: warning (moppius: unknown logical objects "might prevent other objects from loading").
HELPER_PATTERNS: dict[str, re.Pattern[str]] = {
    "start": re.compile(r"^AC_START_(\d+)$"),
    "pit": re.compile(r"^AC_PIT_(\d+)$"),
    "hotlap": re.compile(r"^AC_HOTLAP_START_(\d+)$"),
    "time": re.compile(r"^AC_TIME_(\d+)_([LR])$"),
    "ab": re.compile(r"^AC_AB_(START|FINISH)_([LR])$"),
    "open_start": re.compile(r"^AC_OPEN_START_([LR])$"),
    "open_finish": re.compile(r"^AC_OPEN_FINISH_([LR])$"),
    "audio": re.compile(r"^AC_AUDIO_.+$"),
    "crew": re.compile(r"^AC_CREW_(\d+)$"),
}

#: Track extent sanity bounds (metres) used to detect wrong unit scale.
MIN_TRACK_EXTENT_M = 20.0
MAX_TRACK_EXTENT_M = 30_000.0
MAX_TEXTURE_SIDE = 8192
DDS_MAGIC = b"DDS "
PNG_MAGIC = b"\x89PNG"


def _numbers(names: list[str], pattern: re.Pattern[str]) -> list[int]:
    out = []
    for n in names:
        m = pattern.match(n)
        if m:
            out.append(int(m.group(1)))
    return sorted(out)


def _check_contiguous(report: Report, label: str, numbers: list[int]) -> None:
    if numbers and numbers != list(range(len(numbers))):
        report.warning(
            "HELPER_GAP",
            f"{label} helpers should be numbered 0..{len(numbers) - 1} without gaps, got {numbers}",
        )


def validate_helpers(doc: Kn5Document, meta: TrackMetadata, report: Report) -> None:
    dummies = [n for n in doc.dummy_nodes() if n is not doc.root]
    names = [d.name for d in dummies]
    for mesh in doc.mesh_nodes():
        if mesh.name.startswith("AC_"):
            report.error("HELPER_IS_MESH", "AC_* helpers must be empties, not meshes", mesh.name)
    for d in dummies:
        if not d.name.startswith("AC_"):
            continue
        if not any(p.match(d.name) for p in HELPER_PATTERNS.values()):
            report.warning("HELPER_UNKNOWN", "unrecognised AC_* helper name", d.name)
        if d.children:
            report.error("HELPER_HAS_CHILDREN", "AC_* helpers must not have children", d.name)
        sx = math.sqrt(sum(d.matrix[i] ** 2 for i in (0, 1, 2)))
        sy = math.sqrt(sum(d.matrix[i] ** 2 for i in (4, 5, 6)))
        sz = math.sqrt(sum(d.matrix[i] ** 2 for i in (8, 9, 10)))
        if any(abs(s - 1.0) > 1e-3 for s in (sx, sy, sz)):
            report.warning("HELPER_SCALED", f"helper has scale ({sx:.3f}, {sy:.3f}, {sz:.3f})", d.name)

    starts = _numbers(names, HELPER_PATTERNS["start"])
    pits = _numbers(names, HELPER_PATTERNS["pit"])
    hotlaps = _numbers(names, HELPER_PATTERNS["hotlap"])
    if 0 not in starts:
        report.error("HELPER_START_MISSING", "AC_START_0 is required (car spawn)")
    if 0 not in pits:
        report.error("HELPER_PIT_MISSING", "AC_PIT_0 is required (pit box spawn)")
    if not hotlaps:
        report.hint("HELPER_HOTLAP_MISSING", "no AC_HOTLAP_START_0: hotlap mode will be unavailable")
    _check_contiguous(report, "AC_START", starts)
    _check_contiguous(report, "AC_PIT", pits)

    gates: dict[int, set[str]] = {}
    for n in names:
        m = HELPER_PATTERNS["time"].match(n)
        if m:
            gates.setdefault(int(m.group(1)), set()).add(m.group(2))
    ab: dict[str, set[str]] = {}
    for n in names:
        m = HELPER_PATTERNS["ab"].match(n)
        if m:
            ab.setdefault(m.group(1), set()).add(m.group(2))
    if ab:
        # Point-to-point (hill-climb) timing: both gates, both posts; AC_TIME_n is optional.
        for gate in ("START", "FINISH"):
            if ab.get(gate) != {"L", "R"}:
                report.error("HELPER_AB_UNPAIRED", f"A->B timing needs AC_AB_{gate}_L and AC_AB_{gate}_R")
    elif not gates:
        report.error(
            "HELPER_TIME_MISSING",
            "a timing gate is required: AC_TIME_0_L/R (loop) or AC_AB_START/FINISH_L/R (A->B)",
        )
    for idx, sides in sorted(gates.items()):
        if sides != {"L", "R"}:
            report.error("HELPER_TIME_UNPAIRED", f"AC_TIME_{idx} needs both _L and _R")
    _check_contiguous(report, "AC_TIME", sorted(gates))

    dup = [n for n, c in Counter(names).items() if c > 1 and n.startswith("AC_")]
    for n in dup:
        report.error("HELPER_DUPLICATE", "helper name used more than once", n)

    if meta.pitboxes < 1:
        report.error("META_PITBOXES", "pitboxes must be >= 1")
    if meta.pitboxes > len(pits):
        report.error(
            "META_PITBOXES",
            f"ui pitboxes={meta.pitboxes} but only {len(pits)} AC_PIT_n helpers exist",
        )
    if meta.pitboxes > len(starts):
        report.warning(
            "META_STARTS",
            f"ui pitboxes={meta.pitboxes} but only {len(starts)} AC_START_n helpers: race grid limited",
        )
    report.hint(
        "HELPER_ORIENTATION",
        "helper forward axis is unverified in-game: check that the car spawns facing the "
        "driving direction (docs/coordinate-conversion.md §Helpers)",
    )


def validate_meshes(
    doc: Kn5Document,
    report: Report,
    custom_surfaces: dict[str, SurfaceDef] | None = None,
) -> None:
    meshes = doc.mesh_nodes()
    known = set(DEFAULT_SURFACES) | set(custom_surfaces or {}) | {WALL_KEY}
    keys = set()
    for name, count in Counter(m.name for m in meshes).items():
        if count > 1:
            report.warning("MESH_DUPLICATE_NAME", f"{count} mesh nodes share this name", name)
    for m in meshes:
        _validate_mesh(m, len(doc.materials), report)
        if not m.name.isascii() or " " in m.name:
            report.warning("NAME_CHARS", "use ASCII names without spaces", m.name)
        phys = parse_physics_name(m.name)
        if phys is None:
            if re.match(r"^[0-9]", m.name):
                report.warning("SURF_BAD_NAME", "starts with a digit but is not <n><KEY>[_...]", m.name)
            continue
        if phys.number < 1:
            report.warning("SURF_ZERO_PREFIX", "physics prefix should be >= 1", m.name)
        if phys.key != phys.key.upper():
            report.warning("SURF_LOWERCASE", "surface keys are conventionally upper case", m.name)
        if phys.key not in known:
            report.error("SURF_UNKNOWN_KEY", f"surface key '{phys.key}' has no definition", m.name)
        keys.add(phys.key)
    if "ROAD" not in keys:
        report.error("SURF_NO_ROAD", "no 1ROAD_* mesh: nothing is drivable")
    if WALL_KEY not in keys:
        report.warning("SURF_NO_WALL", "no 1WALL_* mesh: cars can leave the track area")

    positions = [v.position for m in meshes for v in m.vertices]
    if positions:
        ext = max(
            max(p[i] for p in positions) - min(p[i] for p in positions) for i in (0, 2)
        )
        if ext < MIN_TRACK_EXTENT_M:
            report.warning("SCALE_TOO_SMALL", f"horizontal extent {ext:.2f} m: wrong unit scale?")
        if ext > MAX_TRACK_EXTENT_M:
            report.warning("SCALE_TOO_LARGE", f"horizontal extent {ext:.0f} m: wrong unit scale?")


def _validate_mesh(m: MeshNode, material_count: int, report: Report) -> None:
    if not m.indices:
        report.error("MESH_EMPTY", "mesh has no triangles", m.name)
    if len(m.indices) % 3:
        report.error("MESH_INDICES", "index count is not a multiple of 3", m.name)
    if len(m.vertices) > MAX_VERTICES_PER_MESH:
        report.error("MESH_TOO_MANY_VERTICES", f"{len(m.vertices)} > {MAX_VERTICES_PER_MESH}", m.name)
    if any(i >= len(m.vertices) or i < 0 for i in m.indices):
        report.error("MESH_INDEX_RANGE", "index out of range", m.name)
    if not 0 <= m.material_index < material_count:
        report.error("MESH_MATERIAL_RANGE", f"material index {m.material_index} invalid", m.name)
    for v in m.vertices:
        if not all(math.isfinite(x) for x in (*v.position, *v.normal, *v.uv, *v.tangent)):
            report.error("MESH_NON_FINITE", "NaN or infinite vertex data", m.name)
            break
    zero_normals = sum(1 for v in m.vertices if sum(x * x for x in v.normal) < 1e-6)
    if zero_normals:
        report.warning("MESH_ZERO_NORMAL", f"{zero_normals} vertices with zero-length normal", m.name)


def validate_materials(doc: Kn5Document, report: Report) -> None:
    tex_by_name = {t.name: t for t in doc.textures}
    for mat in doc.materials:
        if not mat.textures:
            report.warning("MAT_NO_TEXTURE", "material has no texture mapping", mat.name)
        for tm in mat.textures:
            if tm.texture_name not in tex_by_name:
                report.error("MAT_MISSING_TEXTURE", f"texture '{tm.texture_name}' not embedded", mat.name)
    used = {tm.texture_name for mat in doc.materials for tm in mat.textures}
    for tex in doc.textures:
        if tex.name not in used:
            report.hint("TEX_UNUSED", "embedded texture is not used by any material", tex.name)
        if tex.data[:4] == DDS_MAGIC:
            continue
        if tex.data[:4] != PNG_MAGIC:
            report.error("TEX_FORMAT", "texture data is neither PNG nor DDS", tex.name)
            continue
        size = png_size(tex.data)
        if size and max(size) > MAX_TEXTURE_SIDE:
            report.warning("TEX_TOO_LARGE", f"{size[0]}x{size[1]} exceeds {MAX_TEXTURE_SIDE}", tex.name)
        if size and any(s & (s - 1) for s in size):
            report.hint("TEX_NPOT", f"{size[0]}x{size[1]} is not power-of-two", tex.name)
        report.hint("TEX_PNG", "PNG embedded; DDS with mipmaps is preferable for performance", tex.name)


def validate_document(
    doc: Kn5Document,
    meta: TrackMetadata,
    custom_surfaces: dict[str, SurfaceDef] | None = None,
    report: Report | None = None,
) -> Report:
    report = report if report is not None else Report()
    if not is_valid_slug(meta.slug):
        report.error("META_SLUG", "slug must match ^[a-z0-9][a-z0-9_]{0,62}$", meta.slug)
    if not meta.name.strip():
        report.error("META_NAME", "track name is empty")
    if doc.version != 5:
        report.error("KN5_VERSION", f"only KN5 v5 can be written, got {doc.version}")
    if not isinstance(doc.root, DummyNode):
        report.error("TREE_ROOT", "root node must be a dummy")
    validate_helpers(doc, meta, report)
    validate_meshes(doc, report, custom_surfaces)
    validate_materials(doc, report)
    return report
