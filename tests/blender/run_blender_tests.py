"""Integration checks that need Blender. Run with:

    blender --background --factory-startup --python-exit-code 2 \
        --python tests/blender/run_blender_tests.py -- OUT_DIR

Prints one line per check and exits 1 on the first failure. Wrapped by
tests/integration/test_blender_headless.py (skipped when Blender is absent).
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from _bootstrap import bootstrap, script_args  # noqa: E402

bootstrap()

import bpy  # noqa: E402
from build_scene_blend import build_scene  # noqa: E402

import ac_track_exporter  # noqa: E402
from ac_track_exporter.addon.blender_adapter import collect_document  # noqa: E402
from ac_track_exporter.demo import demo_document, demo_metadata  # noqa: E402
from ac_track_exporter.kn5.reader import parse_kn5_file  # noqa: E402
from ac_track_exporter.pipeline import export_package  # noqa: E402

FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    if not ok:
        FAILURES.append(name)


def scene_fingerprint() -> tuple:
    return tuple(
        (o.name, o.type, len(o.data.polygons) if o.type == "MESH" else 0,
         len(o.data.vertices) if o.type == "MESH" else 0, tuple(round(x, 6) for x in o.matrix_world.translation))
        for o in sorted(bpy.data.objects, key=lambda o: o.name)
    ) + (len(bpy.data.meshes), len(bpy.data.materials), len(bpy.data.images))


def main() -> int:
    out = Path(script_args()[0])
    print(f"Blender {bpy.app.version_string}")
    build_scene()
    before = scene_fingerprint()

    meta = demo_metadata()
    collected = collect_document(bpy.context, meta)
    doc = collected.document
    check("adapter produced no errors", not collected.report.has_errors, collected.report.format())
    check("scene unchanged by collection (non-destructive)", scene_fingerprint() == before)

    ref = demo_document()
    got = {m.name: (m.triangle_count, m.material_index) for m in doc.mesh_nodes()}
    exp = {m.name: (m.triangle_count, m.material_index) for m in ref.mesh_nodes()}
    check("mesh triangles/materials equal to pure-Python path", got == exp, f"{got} vs {exp}")

    def pos_set(node):
        return {tuple(round(c, 4) for c in v.position) for v in node.vertices}

    ref_by_name = {m.name: m for m in ref.mesh_nodes()}
    check(
        "mesh vertex positions equal to pure-Python path",
        all(pos_set(m) == pos_set(ref_by_name[m.name]) for m in doc.mesh_nodes()),
    )
    def uv_mismatches(node, ref_node):
        # Blender stores UVs as float32: compare with a tolerance, matched by position.
        ref_uvs: dict[tuple[float, ...], list] = {}
        for v in ref_node.vertices:
            ref_uvs.setdefault(tuple(round(c, 4) for c in v.position), []).append(v.uv)
        return [(v.position, v.uv) for v in node.vertices
                if not any(abs(v.uv[0] - u[0]) + abs(v.uv[1] - u[1]) < 1e-3
                           for u in ref_uvs.get(tuple(round(c, 4) for c in v.position), []))]

    uv_diff = {m.name: bad[:2] for m in doc.mesh_nodes() if (bad := uv_mismatches(m, ref_by_name[m.name]))}
    check("mesh UVs equal to pure-Python path (not the tangents)", not uv_diff, str(uv_diff))
    counts = {m.name: (len(m.vertices), len(ref_by_name[m.name].vertices)) for m in doc.mesh_nodes()}
    print(f"INFO vertex counts blender vs pure (tangent-dependent): {counts}")
    check("helpers equal", sorted(d.name for d in doc.dummy_nodes()) == sorted(d.name for d in ref.dummy_nodes()))
    helper_ok = all(
        max(abs(a - b) for a, b in zip(d.matrix, r.matrix, strict=True)) < 1e-5
        for d in doc.dummy_nodes() for r in ref.dummy_nodes() if d.name == r.name
    )
    check("helper matrices equal to pure-Python path", helper_ok)
    road = next(m for m in doc.mesh_nodes() if m.name == "1ROAD_main")
    check("road normals point up in AC space (+Y)", all(v.normal[1] > 0.99 for v in road.vertices))

    result = export_package(doc, meta, out, report=collected.report, replace=True)
    parsed = parse_kn5_file(result.package.root / f"{meta.slug}.kn5")
    check("exported KN5 re-parses", parsed.summary()["mesh_count"] == 4)
    check("scene unchanged after export", scene_fingerprint() == before)

    ac_track_exporter.register()
    try:
        bpy.context.scene.ac_track.slug = meta.slug
        bpy.context.scene.ac_track.track_name = meta.name
        bpy.context.scene.ac_track.output_dir = str(out / "via_operator")
        check("operator validate runs", bpy.ops.ac_track.validate() == {"FINISHED"})
        check("operator export runs", bpy.ops.ac_track.export() == {"FINISHED"})
        check("operator export wrote kn5", (out / "via_operator" / meta.slug / f"{meta.slug}.kn5").is_file())
    finally:
        ac_track_exporter.unregister()

    # OSM road (synthetic fixture): Blender path vs pure path
    from ac_track_exporter.geo.centerline import centerline_from_route
    from ac_track_exporter.geo.osm import load_osm
    from ac_track_exporter.geo.road_builder import road_metadata, road_scene
    from ac_track_exporter.geo.route import build_route
    from ac_track_exporter.scenespec import scene_document

    osm = load_osm(ROOT / "tests" / "fixtures" / "synthetic_road.osm")
    cl = centerline_from_route(build_route(osm, [101, 102, 103]))
    spec = road_scene(cl)
    build_scene(spec)
    road_meta = road_metadata(cl, "test_road", "Test Road")
    got_road = collect_document(bpy.context, road_meta)
    check("road: adapter produced no errors", not got_road.report.has_errors, got_road.report.format())
    ref_road = scene_document(spec, "test_road")
    g = {m.name: (m.triangle_count, m.material_index) for m in got_road.document.mesh_nodes()}
    e = {m.name: (m.triangle_count, m.material_index) for m in ref_road.mesh_nodes()}
    check("road: triangles/materials equal to pure-Python path", g == e, f"{g} vs {e}")
    road_res = export_package(got_road.document, road_meta, out / "road", report=got_road.report, replace=True)
    check("road: package exported", (road_res.package.root / "test_road.kn5").is_file())

    # A coarse grid must share the exact verge edge instead of lying below it.
    from ac_track_exporter.addon.terrain_adapter import stitch_ground
    from ac_track_exporter.scenespec import SpecMesh

    empty_uv = []
    left = SpecMesh("left", "mat_grass", [
        (-3.6, 0, 9.95), (-3, 0, 10), (-3.6, 100, 19.95), (-3, 100, 20),
    ], [], empty_uv)
    right = SpecMesh("right", "mat_grass", [
        (3, 0, 10), (3.6, 0, 9.95), (3, 100, 20), (3.6, 100, 19.95),
    ], [], empty_uv)
    coarse = SpecMesh("ground", "mat_grass", [
        (-30, -30, -10), (30, -30, 50), (30, 130, 50), (-30, 130, -10),
        (-15, 50, -10), (15, 50, 50),
    ], [], empty_uv)
    stitched = stitch_ground(coarse, left, right)
    seam = left.positions[::2] + right.positions[1::2]
    used = {i for face in stitched.faces for i in face}
    check("terrain shares exact verge elevations", all(
        min(sum((a - b) ** 2 for a, b in zip(p, stitched.positions[i], strict=True)) for i in used) < 1e-8
        for p in seam
    ))
    centroids = [tuple(sum(stitched.positions[i][axis] for i in face) / len(face) for axis in (0, 1))
                 for face in stitched.faces]
    check("terrain corridor is cut out", not any(-3.6 < x < 3.6 and 0 < y < 100 for x, y in centroids))
    # The terrain closes each road end on the same points as verge and asphalt: no T-junctions.
    edges: dict[tuple[tuple[float, float], ...], int] = {}
    for face in stitched.faces:
        for a, b in zip(face, face[1:] + face[:1], strict=True):
            key = tuple(sorted((tuple(round(c, 4) for c in stitched.positions[a][:2]),
                                tuple(round(c, 4) for c in stitched.positions[b][:2]))))
            edges[key] = edges.get(key, 0) + 1
    end_edges = [e for e, n in edges.items()
                 if n == 1 and e[0][1] == e[1][1] and e[0][1] in (0.0, 100.0)
                 and abs(e[0][0]) <= 3.6 and abs(e[1][0]) <= 3.6]
    check("terrain splits each road end at the road edges", sorted(end_edges) == sorted([
        ((-3.6, 0.0), (-3.0, 0.0)), ((3.0, 0.0), (3.6, 0.0)), ((-3.6, 100.0), (-3.0, 100.0)),
        ((3.0, 100.0), (3.6, 100.0)), ((-3.0, 0.0), (3.0, 0.0)), ((-3.0, 100.0), (3.0, 100.0)),
    ]), str(sorted(end_edges)))

    print(f"{len(FAILURES)} failure(s)")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
