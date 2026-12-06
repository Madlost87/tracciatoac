"""Find where along the road the car was when the driver took F8 screenshots.

Used for profile corrections reported in game (manual, chapter 05 "Correggere le dune"):
the driver stops and takes one screenshot where a wavy climb/descent starts and one where
it ends; this script reads the session replay and prints the station (metres from the
start) of each screenshot, plus the ``continuous_grade_m`` entry for the project file.

    .venv\\Scripts\\python.exe scripts\\locate_screenshots.py --last 2

Read-only. Replay layout (AC ``.acreplay`` v16, reverse-engineered, not documented by
Kunos): header = version, recording rate (double, frames per second), weather, track,
layout, car count, frames; the car block stores one fixed-size record per frame that
starts with the position (3 x float32, KN5 axes X, Y up, Z). The record offset and size
are found by matching positions to the centreline, so they need not be hard-coded.
The replay file name carries the time it was saved (end of session), which anchors the
frames to the clock; screenshots are matched by their file time.
"""

from __future__ import annotations

import argparse
import json
import math
import struct
import sys
from datetime import datetime
from pathlib import Path

AC_DOCS = Path.home() / "Documents" / "Assetto Corsa"
ROOT = Path(__file__).resolve().parents[1]


def newest(folder: Path, pattern: str, count: int) -> list[Path]:
    files = sorted(folder.glob(pattern), key=lambda p: p.stat().st_mtime)
    return files[-count:]


def read_header(data: bytes) -> tuple[float, str, int]:
    off = 4
    rate = struct.unpack_from("<d", data, off)[0]
    off += 8
    strings = []
    for _ in range(3):
        n = struct.unpack_from("<i", data, off)[0]
        off += 4
        strings.append(data[off:off + n].decode("utf-8", "replace"))
        off += n
    _cars, _index, frames = struct.unpack_from("<3i", data, off)
    return rate, strings[1], frames


def station_index(points: list[list[float]]):
    pts = [(p[0], p[2], -p[1]) for p in points]  # centreline -> KN5 X, Y, Z
    grid: dict[tuple[int, int], list[int]] = {}
    for i, q in enumerate(pts):
        grid.setdefault((int(q[0] // 10), int(q[2] // 10)), []).append(i)

    def nearest(x: float, y: float, z: float) -> tuple[float, int] | None:
        if not all(math.isfinite(v) and abs(v) < 1e5 for v in (x, y, z)):
            return None
        best = None
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                for i in grid.get((int(x // 10) + a, int(z // 10) + b), ()):
                    d = math.dist((x, y, z), pts[i])
                    if best is None or d < best[0]:
                        best = (d, i)
        return best

    return nearest


def car_positions(data: bytes, frames: int, nearest) -> tuple[int, int]:
    """(offset of the first position, record size) found by matching the road."""
    def pos(o: int) -> tuple[float, float, float]:
        return struct.unpack_from("<3f", data, o)

    def plausible(first: int, size: int) -> bool:
        # on the road in 50 frames spread over the session, and moving at most 3 m per frame
        if first + (frames - 1) * size + 12 > len(data):
            return False
        for k in range(0, frames - 1, max(1, frames // 50)):
            a, b = pos(first + k * size), pos(first + (k + 1) * size)
            h = nearest(*a)
            if h is None or h[0] > 4 or math.dist(a, b) > 3:
                return False
        return True

    for first in range(64, min(len(data) - 12, 200_000)):
        h = nearest(*pos(first))
        if h is None or h[0] > 4:
            continue
        for size in range(120, 600):
            if plausible(first, size):
                return first, size
    raise SystemExit("car positions not found in the replay (another track, or a new replay format?)")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--replay", type=Path, help="default: newest file in Documents\\Assetto Corsa\\replay\\temp")
    ap.add_argument("--centerline", type=Path,
                    default=ROOT / "build/mizzole-castagne/mizzole_castagne.centerline.json")
    ap.add_argument("--last", type=int, default=2, help="use the newest N screenshots (default 2)")
    ap.add_argument("screenshots", nargs="*", type=Path, help="screenshot files (default: --last newest)")
    args = ap.parse_args()

    replay = args.replay or newest(AC_DOCS / "replay" / "temp", "*.acreplay", 1)[0]
    shots = args.screenshots or newest(AC_DOCS / "screens", "*.jpg", args.last)
    data = replay.read_bytes()
    rate, track, frames = read_header(data)
    cl = json.loads(args.centerline.read_text(encoding="utf-8"))
    spacing = float(cl["spacing_m"])
    nearest = station_index(cl["points"])
    first, size = car_positions(data, frames, nearest)
    saved = datetime.strptime(replay.name.split("_")[1], "%d%m%y-%H%M%S")
    print(f"replay {replay.name}: track {track}, {frames} frames at {rate:g}/s "
          f"({frames / rate:.0f} s, saved {saved:%H:%M:%S})")

    def at(k: int) -> tuple[float, float]:
        x, y, z = struct.unpack_from("<3f", data, first + k * size)
        hit = nearest(x, y, z)
        return (hit[1] * spacing if hit else float("nan")), y

    stations = []
    for shot in shots:
        taken = datetime.fromtimestamp(shot.stat().st_mtime)
        k = round(frames - 1 - (saved - taken).total_seconds() * rate)
        if not 0 <= k < frames:
            print(f"{shot.name}: taken outside this replay, skipped")
            continue
        s, y = at(k)
        s_before, _ = at(max(0, k - int(rate)))
        moving = abs(s - s_before) > 2
        stations.append(s)
        print(f"{shot.name}: {taken:%H:%M:%S} -> {s:.0f} m from the start, height {y:.1f} m"
              + ("  (car MOVING: check the time match)" if moving else "  (car stopped)"))
    if len(stations) == 2:
        a, b = sorted(stations)
        print(f'\nproject file: "continuous_grade_m": [[{a:.0f}, {b:.0f}]]  '
              f"({'climb' if stations[1] > stations[0] else 'descent'} as driven)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
