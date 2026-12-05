from pathlib import Path

import pytest

from ac_track_exporter.geo.dtm import AsciiGrid, TerrainError, TerrainMosaic


def write_grid(path: Path, header: str = "xllcorner 0\nyllcorner 0", rows: str = "20 30\n0 10") -> Path:
    path.write_text(f"ncols 2\nnrows 2\n{header}\ncellsize 10\nNODATA_value -9999\n{rows}\n")
    return path


def test_north_south_order_corner_origin_and_bilinear_interpolation(tmp_path):
    grid = AsciiGrid.load(write_grid(tmp_path / "grid.asc"))
    terrain = TerrainMosaic([grid])
    assert terrain.sample(5, 5) == 0
    assert terrain.sample(5, 15) == 20
    assert terrain.sample(10, 10) == 15


def test_center_origin_has_no_half_cell_shift(tmp_path):
    grid = AsciiGrid.load(write_grid(tmp_path / "grid.asc", "xllcenter 5\nyllcenter 5"))
    assert TerrainMosaic([grid]).sample(5, 5) == 0


def test_interpolation_across_tile_seam(tmp_path):
    left = AsciiGrid.load(write_grid(tmp_path / "left.asc"))
    right = AsciiGrid.load(write_grid(tmp_path / "right.asc", "xllcenter 25\nyllcenter 5", "40 50\n20 30"))
    assert TerrainMosaic([left, right]).sample(20, 10) == 25


def test_missing_coverage_and_nodata_are_errors(tmp_path):
    grid = AsciiGrid.load(write_grid(tmp_path / "grid.asc", rows="20 -9999\n0 10"))
    terrain = TerrainMosaic([grid])
    assert terrain.sample(5, 5) == 0  # a zero-weight NoData corner must not invalidate an exact sample
    with pytest.raises(TerrainError, match="NoData"):
        terrain.sample(10, 10)
    with pytest.raises(TerrainError, match="coverage"):
        terrain.sample(-5, 5)


def test_bad_row_lengths_are_rejected(tmp_path):
    path = write_grid(tmp_path / "grid.asc", rows="20\n0 10")
    with pytest.raises(TerrainError, match="dimensions"):
        AsciiGrid.load(path)
