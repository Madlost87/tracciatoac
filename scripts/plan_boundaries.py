"""Write assets/mizzole-boundaries.json: boundary modules on the open meadow verges.

The open stretches were measured on the built scene on 6 December 2026: no fence, wall,
hedge, vineyard, guardrail or tree within 8 m of the edge for at least 40 m. Each one is
classified with OSM land use (vineyard, orchard) and the distance to the nearest building
(<= 25 m: houses). The file is meant to be edited by hand afterwards; rerun only to start over.

    .venv\\Scripts\\python.exe scripts\\plan_boundaries.py
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# (side, start, end, context, modules in turn)
STRETCHES = (
    ("left", 730, 930, "campagna", ("staccionata_croce", "paracarri_catena")),
    ("left", 1040, 1095, "campagna", ("siepe_spontanea",)),
    ("left", 1550, 1650, "uliveto", ("muretto_secco_lavanda",)),
    ("left", 3030, 3080, "uliveto", ("muretto_secco_lavanda",)),
    ("left", 4155, 4840, "frutteto e case", ("rete_pali_legno", "muretto_secco_lavanda", "siepe_lauro")),
    ("left", 4845, 4885, "case", ("muro_edera",)),
    ("left", 5305, 5500, "campagna", ("siepe_spontanea", "staccionata_croce")),
    ("left", 7155, 7225, "case", ("muretto_cancellata", "aiuola")),
    ("right", 525, 660, "frutteto", ("rete_pali_legno",)),
    ("right", 735, 830, "vigneto", ("vigneto_pali",)),
    ("right", 905, 1060, "vigneto", ("vigneto_pali",)),
    ("right", 2165, 2205, "case", ("siepe_lauro",)),
    ("right", 3605, 3645, "case", ("aiuola", "muro_edera")),
    ("right", 3670, 3745, "case", ("muretto_cancellata", "aiuola")),
    ("right", 4270, 4500, "frutteto", ("rete_pali_legno",)),
    ("right", 4550, 4840, "frutteto e case", ("muretto_secco_lavanda", "rete_pali_legno")),
    ("right", 5620, 5660, "case", ("siepe_lauro",)),
    ("right", 5875, 6045, "campagna", ("staccionata_croce", "paracarri_catena", "siepe_spontanea")),
    ("right", 6925, 7095, "case", ("muro_edera", "siepe_lauro", "aiuola")),
    ("right", 7195, 7255, "case", ("aiuola", "muretto_cancellata")),
)
GAP_M = {"muro_edera": 1.8, "muretto_secco_lavanda": 2.1}
SHORT = {"aiuola": (4.0, 8.0), "paracarri_catena": (6.0, 12.0)}  # short pieces


def main() -> None:
    cl = json.loads((ROOT / "build/mizzole-castagne/mizzole_castagne.centerline.json").read_text(encoding="utf-8"))
    pts = [p[:2] for p in cl["points"]]
    arc = [0.0]
    for a, b in zip(pts, pts[1:], strict=False):
        arc.append(arc[-1] + math.dist(a, b))

    def heading(s: float) -> float:
        i = min(len(arc) - 2, max(0, next((k for k in range(len(arc) - 1) if arc[k + 1] >= s), len(arc) - 2)))
        a, b = pts[i], pts[i + 1]
        return math.atan2(b[1] - a[1], b[0] - a[0])

    def turn(s: float) -> float:  # + = left, degrees over 40 m
        d = heading(s + 20) - heading(s - 20)
        return math.degrees((d + math.pi) % math.tau - math.pi)

    rng = random.Random(20261206)
    rows = []
    for side, a, b, context, modules in STRETCHES:
        s, k = a + 3.0, 0
        while s < b - 6:
            module = modules[k % len(modules)]
            lo, hi = SHORT.get(module, (25.0, 60.0))
            end = min(b - 3.0, s + rng.uniform(lo, hi))
            if end - s < min(lo, 4.0):
                break
            mid = (s + end) / 2
            outside = (turn(mid) < -15) if side == "left" else (turn(mid) > 15)
            gap = GAP_M.get(module, 1.6) + (1.0 if outside else 0.0)
            rows.append({"module": module, "start_m": round(s, 1), "end_m": round(end, 1), "side": side,
                         "gap_m": gap, "source": "placed",
                         "reference": f"prato aperto ({context}), misurato sulla scena 6 dic 2026"
                                      + ("; esterno curva, più lontano" if outside else "")})
            gap_lo, gap_hi = (6.0, 12.0) if module in SHORT else (3.0, 6.0)
            s = end + rng.uniform(gap_lo, gap_hi)
            k += 1
    out = ROOT / "assets/mizzole-boundaries.json"
    out.write_text("[\n" + ",\n".join("  " + json.dumps(r, ensure_ascii=False) for r in rows) + "\n]\n",
                   encoding="utf-8")
    by = {}
    for r in rows:
        by[r["module"]] = by.get(r["module"], 0) + r["end_m"] - r["start_m"]
    print(len(rows), "rows", {k: round(v) for k, v in sorted(by.items())})


if __name__ == "__main__":
    main()
