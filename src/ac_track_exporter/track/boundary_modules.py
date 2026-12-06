"""Ten roadside boundary modules for open meadow verges (no Blender needed here).

A layout row names a module, a stretch and a side; :func:`expand` turns it into the plain
fence rows ``addon.fence_adapter.place_fences`` already draws: cutout cards that follow the
ground, low walls (``base_m``) of a chosen material, stone bollards. Gaps for drives are
left between rows in the layout file, not here.

Parts: ``type`` (card texture key or ``wall`` / ``bollards``), ``dg`` lateral offset from the
row's gap (positive = away from the road), ``height_m``, ``base_m`` + ``base_material``.
Soft parts (flowers, ivy, lavender, wild hedge, chain) get no collision wall; walls,
railings, laurel hedges and fences do (``collision_adapter`` reads ``SCENERY_fence_*``).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

# kind -> (texture, metres the texture covers, nominal height, v range, v repeats)
CARD_TYPES: dict[str, tuple[str, float, float, tuple[float, float], bool]] = {
    "ivy": ("fence_ivy.png", 1.4, 1.4, (0.0, 1.0), False),
    "flowers": ("fence_flowers.png", 0.6, 0.6, (0.0, 1.0), False),
    "laurel": ("fence_laurel.png", 1.6, 1.6, (0.0, 1.0), False),
    "bramble": ("fence_bramble.png", 1.5, 1.5, (0.0, 1.0), False),
    "lavender": ("fence_lavender.png", 0.7, 0.7, (0.0, 1.0), False),
    "vineyard_posts": ("fence_vineyard_posts.png", 1.8, 1.8, (0.0, 1.0), False),
    "wire_square": ("fence_wire_square.png", 1.2, 1.2, (0.0, 1.0), False),
    "cross": ("fence_cross.png", 1.1, 1.1, (0.0, 1.0), False),
    "chain": ("fence_chain.png", 0.7, 0.7, (0.0, 1.0), False),
}
SOFT_KINDS = frozenset({"ivy", "flowers", "lavender", "bramble", "chain"})
SOLID_KINDS = ("wall", "bollards")  # geometry only, drawn with ``base_material``


def _p(kind: str, height: float = 0.0, dg: float = 0.0, base: float = 0.0, material: str = "",
       soft: bool = False) -> dict[str, Any]:
    return {"type": kind, "height_m": height, "dg": dg, "base_m": base, "base_material": material,
            "soft": soft}


MODULES: dict[str, tuple[dict[str, Any], ...]] = {
    # near houses
    "muro_edera": (_p("wall", base=1.2, material="mat_stone"), _p("ivy", 1.3, dg=-0.15)),
    "muretto_cancellata": (_p("bars_iron", 1.0, base=0.6, material="mat_sample_plaster"),),
    "aiuola": (_p("wall", base=0.15, material="mat_stone", soft=True), _p("flowers", 0.55, dg=0.3),
               _p("flowers", 0.45, dg=0.65)),
    "siepe_lauro": (_p("laurel", 1.6), _p("laurel", 1.6, dg=0.6)),
    # vineyards
    "vigneto_pali": (_p("vineyard_posts", 1.8),),
    # orchards and olive groves
    "rete_pali_legno": (_p("wire_square", 1.2),),
    "muretto_secco_lavanda": (_p("wall", base=0.6, material="mat_drystone_wall"),
                              _p("lavender", 0.6, dg=-0.45)),
    # open countryside
    "staccionata_croce": (_p("cross", 1.1),),
    "siepe_spontanea": (_p("bramble", 1.5), _p("bramble", 1.2, dg=0.7)),
    "paracarri_catena": (_p("bollards", 0.7, material="mat_stone"), _p("chain", 0.7)),
}
# Closest any part may come to the carriageway edge.
MIN_EDGE_M = 1.2


def layout_path() -> Path | None:
    return next((p / "assets" / "mizzole-boundaries.json" for p in Path(__file__).resolve().parents
                 if (p / "assets" / "mizzole-boundaries.json").is_file()), None)


def expand(rows: list[dict[str, Any]], length_m: float) -> list[dict[str, Any]]:
    """Module rows -> fence rows (same keys as ``mizzole-fences-streetview.json`` plus extras)."""
    out: list[dict[str, Any]] = []
    for row in rows:
        module = row.get("module")
        if module not in MODULES:
            raise ValueError(f"Unknown boundary module in {row}")
        if row.get("side") not in ("left", "right") or row.get("source") != "placed":
            raise ValueError(f"Boundary row needs side left/right and source 'placed': {row}")
        s0, s1 = float(row["start_m"]), float(row["end_m"])
        if not 0 <= s0 < s1 or s0 >= length_m:
            raise ValueError(f"Invalid boundary stations {row}")
        gap = float(row["gap_m"])
        for part in MODULES[module]:
            g = gap + part["dg"]
            if g < MIN_EDGE_M:
                raise ValueError(f"{module} part {part['type']} would stand {g:.2f} m from the road: {row}")
            fence = {"type": part["type"], "start_m": s0, "end_m": s1, "side": row["side"], "gap_m": g,
                     "module": module, "soft": part["soft"] or part["type"] in SOFT_KINDS}
            if part["height_m"]:
                fence["height_m"] = part["height_m"]
            if part["base_m"]:
                fence["base_m"] = part["base_m"]
            if part["base_material"]:
                fence["base_material"] = part["base_material"]
            out.append(fence)
    return out


def load(path: Path, length_m: float) -> list[dict[str, Any]]:
    return expand(json.loads(path.read_text(encoding="utf-8")), length_m)
