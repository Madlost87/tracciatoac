import json
from pathlib import Path

import pytest

from ac_track_exporter.track import boundary_modules as bm

ROOT = Path(__file__).resolve().parents[2]


def row(module: str, gap: float = 1.6) -> dict:
    return {"module": module, "start_m": 10, "end_m": 40, "side": "left", "gap_m": gap, "source": "placed"}


def test_ten_modules_with_textures_on_disk():
    assert len(bm.MODULES) == 10
    for kind, (texture, *_rest) in bm.CARD_TYPES.items():
        assert (ROOT / "assets/props" / texture).is_file(), kind


def test_expand_wall_with_ivy_in_front():
    parts = bm.expand([row("muro_edera", 1.8)], 1000)
    wall = next(p for p in parts if p["type"] == "wall")
    ivy = next(p for p in parts if p["type"] == "ivy")
    assert wall["base_m"] == 1.2 and wall["base_material"] == "mat_stone" and not wall["soft"]
    assert ivy["gap_m"] == pytest.approx(1.65) and ivy["soft"]


def test_soft_modules_have_no_hard_parts():
    for module in ("aiuola", "siepe_spontanea"):
        assert all(p["soft"] for p in bm.expand([row(module)], 1000)), module


def test_parts_never_closer_than_the_minimum():
    with pytest.raises(ValueError, match="from the road"):
        bm.expand([row("muretto_secco_lavanda", 1.5)], 1000)  # lavender 45 cm nearer than the wall


def test_rejects_unknown_module_and_missing_source():
    with pytest.raises(ValueError):
        bm.expand([row("castello")], 1000)
    bad = row("aiuola")
    bad["source"] = "street_view"
    with pytest.raises(ValueError):
        bm.expand([bad], 1000)


def test_mizzole_layout_uses_all_modules_and_leaves_gaps():
    rows = json.loads((ROOT / "assets/mizzole-boundaries.json").read_text(encoding="utf-8"))
    bm.expand(rows, 7369)
    assert {r["module"] for r in rows} == set(bm.MODULES)
    for side in ("left", "right"):
        spans = sorted((r["start_m"], r["end_m"]) for r in rows if r["side"] == side)
        for (_, end), (start, _) in zip(spans, spans[1:], strict=False):
            assert start - end >= 3.0  # a drive or a field gate between two pieces
