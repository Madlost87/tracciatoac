"""Baked vegetation impostors: present, small and power-of-two (they ship inside the KN5)."""

from __future__ import annotations

import struct
from pathlib import Path

import pytest

ASSETS = Path(__file__).resolve().parents[2] / "assets" / "vegetation"
FILES = ["tree_broadleaf_0.png", "tree_broadleaf_1.png", "tree_broadleaf_2.png",
         "bushes_atlas.png", "verge_atlas.png", "meadow_tile.png"]


def _size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()[:24]
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    return struct.unpack(">II", data[16:24])


@pytest.mark.parametrize("name", FILES)
def test_impostor_is_small_power_of_two_png(name: str) -> None:
    path = ASSETS / name
    assert path.is_file(), f"missing {name}: run scripts/bake_vegetation_impostors.py"
    w, h = _size(path)
    assert w <= 512 and h <= 512
    assert w & (w - 1) == 0 and h & (h - 1) == 0
    assert path.stat().st_size < 1_200_000


def test_licence_note_is_shipped() -> None:
    text = (ASSETS / "README.md").read_text(encoding="utf-8")
    assert "CC0" in text and "polyhaven.com" in text
