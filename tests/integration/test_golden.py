"""Golden tests: the demo document must serialize to exactly the stored bytes.

If this fails after an INTENTIONAL change, run scripts/update_golden.py and
explain the change in CHANGELOG.md. If it fails unexpectedly on another
platform, compare the structural summary first: a libm difference in
math.cos could change float bits (docs/testing-strategy.md §Golden).
"""

import hashlib
import json
import sys
from pathlib import Path

from ac_track_exporter.demo import demo_document
from ac_track_exporter.kn5.reader import parse_kn5
from ac_track_exporter.kn5.writer import write_kn5

ROOT = Path(__file__).resolve().parents[2]
GOLDEN = ROOT / "tests" / "golden"
sys.path.insert(0, str(ROOT / "scripts"))
from update_golden import golden_summary  # noqa: E402


def test_structure_matches_golden_summary():
    expected = json.loads((GOLDEN / "actx_demo_ring.summary.json").read_text())
    got = golden_summary(write_kn5(demo_document()))
    for key in ("version", "textures", "materials", "tree", "meshes", "vertex_count", "triangle_count"):
        assert got[key] == expected[key], key


def test_bytes_match_golden_file():
    data = write_kn5(demo_document())
    golden = (GOLDEN / "actx_demo_ring.kn5").read_bytes()
    assert hashlib.sha256(data).hexdigest() == hashlib.sha256(golden).hexdigest()


def test_golden_file_parses_and_contains_no_foreign_content():
    parsed = parse_kn5((GOLDEN / "actx_demo_ring.kn5").read_bytes())
    assert {t.name for t in parsed.textures} == {"road.png", "grass.png", "wall.png"}
    assert all(m.shader == "ksPerPixel" for m in parsed.materials)
