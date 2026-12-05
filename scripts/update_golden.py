"""Regenerate golden files from the procedural demo (project-generated data only).

    python scripts/update_golden.py

Run ONLY for an intentional format change, and record why in CHANGELOG.md:
the golden test exists to catch unintentional byte changes.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bootstrap import bootstrap  # noqa: E402

bootstrap()

from ac_track_exporter.demo import demo_document  # noqa: E402
from ac_track_exporter.kn5.reader import parse_kn5  # noqa: E402
from ac_track_exporter.kn5.writer import write_kn5  # noqa: E402

GOLDEN = Path(__file__).resolve().parent.parent / "tests" / "golden"


def golden_summary(data: bytes) -> dict[str, object]:
    parsed = parse_kn5(data)
    summary = parsed.summary()
    summary["sha256"] = hashlib.sha256(data).hexdigest()
    summary["meshes"] = {
        n.name: {"vertices": n.vertex_count, "triangles": n.triangle_count, "material": n.material_index}
        for n, _ in parsed.walk()
        if n.node_class == 2
    }
    return summary


def main() -> None:
    data = write_kn5(demo_document())
    (GOLDEN / "actx_demo_ring.kn5").write_bytes(data)
    (GOLDEN / "actx_demo_ring.summary.json").write_text(
        json.dumps(golden_summary(data), indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(f"wrote {len(data)} bytes, sha256 {hashlib.sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
