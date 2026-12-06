"""End-to-end without Blender: demo document -> validated package on disk."""

import json

import pytest

from ac_track_exporter.cli import main
from ac_track_exporter.core.diagnostics import ExportAborted
from ac_track_exporter.demo import demo_document, demo_metadata
from ac_track_exporter.kn5.reader import parse_kn5_file
from ac_track_exporter.pipeline import export_package
from ac_track_exporter.track.images import is_placeholder_png


def test_package_layout_and_roundtrip(tmp_path):
    doc, meta = demo_document(), demo_metadata()
    result = export_package(doc, meta, tmp_path)
    root = result.package.root
    assert sorted(result.package.files) == sorted(
        [
            "actx_demo_ring.kn5", "data/map.ini", "data/surfaces.ini", "ui/ui_track.json", "ui/preview.png",
            "ui/outline.png", "map.png", "ac_track_exporter.json",
        ]
    )
    parsed = parse_kn5_file(root / "actx_demo_ring.kn5")
    # Round-trip against the input model
    assert [t.name for t in parsed.textures] == [t.name for t in doc.textures]
    assert [m.name for m in parsed.materials] == [m.name for m in doc.materials]
    assert [(n.name, d) for n, d in parsed.walk()] == [(n.name, d) for n, d in doc.iter_nodes()]
    for pn, (dn, _) in zip([n for n, _ in parsed.walk()], doc.iter_nodes(), strict=True):
        if pn.node_class == 2:
            assert (pn.vertex_count, pn.triangle_count, pn.material_index) == (
                len(dn.vertices), dn.triangle_count, dn.material_index,
            )
            assert pn.indices == dn.indices
    surfaces = (root / "data" / "surfaces.ini").read_text()
    assert "KEY=ROAD" in surfaces and "KEY=GRASS" in surfaces and "KEY=WALL" not in surfaces
    ui = json.loads((root / "ui" / "ui_track.json").read_text())
    assert ui["pitboxes"] == "1"
    for rel in result.package.placeholders:
        assert is_placeholder_png((root / rel).read_bytes())


def test_existing_output_needs_replace(tmp_path):
    export_package(demo_document(), demo_metadata(), tmp_path)
    with pytest.raises(FileExistsError):
        export_package(demo_document(), demo_metadata(), tmp_path)
    export_package(demo_document(), demo_metadata(), tmp_path, replace=True)


def test_foreign_folder_never_replaced(tmp_path):
    (tmp_path / "actx_demo_ring").mkdir()
    (tmp_path / "actx_demo_ring" / "keep.txt").write_text("x")
    with pytest.raises(FileExistsError, match="not produced by this tool"):
        export_package(demo_document(), demo_metadata(), tmp_path, replace=True)
    assert (tmp_path / "actx_demo_ring" / "keep.txt").exists()


def test_errors_abort_before_writing(tmp_path):
    doc = demo_document()
    doc.root.children = [c for c in doc.root.children if c.name != "AC_START_0"]
    with pytest.raises(ExportAborted):
        export_package(doc, demo_metadata(), tmp_path)
    assert not any(tmp_path.iterdir())


def test_cli_demo_inspect_install_dry_run(tmp_path, capsys):
    assert main(["demo", str(tmp_path / "build")]) == 0
    kn5 = tmp_path / "build" / "actx_demo_ring" / "actx_demo_ring.kn5"
    assert main(["inspect", str(kn5), "--json"]) == 0
    assert '"mesh_count": 4' in capsys.readouterr().out
    tracks = tmp_path / "AC" / "content" / "tracks"
    tracks.mkdir(parents=True)
    args = ["install", str(kn5.parent), "--tracks-dir", str(tracks), "--backup-dir", str(tmp_path / "bk")]
    assert main(args) == 0
    assert not (tracks / "actx_demo_ring").exists()
    assert main([*args, "--apply"]) == 0
    assert (tracks / "actx_demo_ring" / "actx_demo_ring.kn5").exists()


def test_cli_inspect_rejects_garbage(tmp_path):
    bad = tmp_path / "x.kn5"
    bad.write_bytes(b"nope")
    assert main(["inspect", str(bad)]) == 2


def test_map_ini_places_the_road_on_map_png(tmp_path):
    from ac_track_exporter.track import images
    from ac_track_exporter.track.package import MAP_MARGIN_PX, MAP_SIZE_PX, _road_triangles, render_map_ini

    doc = demo_document()
    road = _road_triangles(doc)
    ini = dict(line.split("=") for line in render_map_ini(road).splitlines()[1:])
    _, _, _, w, h = images.top_down_frame(road, MAP_SIZE_PX, MAP_MARGIN_PX)
    assert (int(ini["WIDTH"]), int(ini["HEIGHT"])) == (w, h)
    scale, ox, oz = float(ini["SCALE_FACTOR"]), float(ini["X_OFFSET"]), float(ini["Z_OFFSET"])
    xs = [(p[0] + ox) / scale for t in road for p in t]
    zs = [(p[2] + oz) / scale for t in road for p in t]
    # the footprint fills the image inside the margin, as drawn in map.png
    assert min(xs) == pytest.approx(MAP_MARGIN_PX, abs=0.01) and min(zs) == pytest.approx(MAP_MARGIN_PX, abs=0.01)
    assert max(xs) <= w - MAP_MARGIN_PX + 1 and max(zs) <= h - MAP_MARGIN_PX + 1
