"""Make ``src/`` importable when a script runs inside Blender's Python.

Blender does not see the project's virtualenv; scripts call
``bootstrap()`` before importing ac_track_exporter.
"""

from __future__ import annotations

import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src"


def bootstrap() -> None:
    if str(SRC) not in sys.path:
        sys.path.insert(0, str(SRC))


def script_args() -> list[str]:
    """Arguments after ``--`` on the Blender command line (or all, outside Blender)."""
    argv = sys.argv
    return argv[argv.index("--") + 1:] if "--" in argv else argv[1:]
