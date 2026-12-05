"""Runs tests/blender/run_blender_tests.py inside Blender if one is available.

Set ACTX_BLENDER to choose the executable; otherwise `blender` on PATH is used.
"""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BLENDER = os.environ.get("ACTX_BLENDER") or shutil.which("blender")


@pytest.mark.blender
@pytest.mark.skipif(BLENDER is None, reason="Blender executable not found")
def test_blender_integration(tmp_path):
    proc = subprocess.run(
        [
            BLENDER, "--background", "--factory-startup", "--python-exit-code", "2",
            "--python", str(ROOT / "tests" / "blender" / "run_blender_tests.py"), "--", str(tmp_path),
        ],
        capture_output=True, text=True, timeout=600,
    )
    print(proc.stdout[-4000:])
    assert proc.returncode == 0, proc.stdout[-4000:] + proc.stderr[-2000:]
    assert "0 failure(s)" in proc.stdout
