"""OSM file -> centerline -> road package, through the CLI. No network."""

import json
from pathlib import Path

from ac_track_exporter.cli import main
from ac_track_exporter.kn5.reader import parse_kn5_file

FIXTURE = Path(__file__).parents[1] / "fixtures" / "synthetic_road.osm"


def test_cli_osm_to_package(tmp_path, capsys):
    cl_path = tmp_path / "r.centerline.json"
    assert main(["osm-centerline", str(FIXTURE), "--way", "101,102", "--way", "103", "--smooth", "6",
                 "--out", str(cl_path)]) == 0
    out = capsys.readouterr().out
    assert "A->B" in out and "keep it out of public repositories" in out
    assert json.loads(cl_path.read_text())["source"]["kind"] == "osm"

    assert main(["road", str(cl_path), str(tmp_path / "pkg"), "--slug", "test_road", "--name", "Test Road"]) == 0
    root = tmp_path / "pkg" / "test_road"
    parsed = parse_kn5_file(root / "test_road.kn5")
    names = {n.name for n, _ in parsed.walk()}
    assert {"1ROAD_main", "AC_START_0", "AC_HOTLAP_START_0", "AC_AB_START_L", "AC_AB_FINISH_R"} <= names
    assert (root / "data" / "map.ini").is_file()
    ui = json.loads((root / "ui" / "ui_track.json").read_text())
    assert "OpenStreetMap" in ui["description"] and ui["run"] == "A to B"
    assert "KEY=GRASS" in (root / "data" / "surfaces.ini").read_text()


def test_cli_reports_bad_selection(tmp_path, capsys):
    rc = main(["osm-centerline", str(FIXTURE), "--way", "101,103", "--out", str(tmp_path / "x.json")])
    assert rc == 2 and "continuous" in capsys.readouterr().err
    assert not (tmp_path / "x.json").exists()
