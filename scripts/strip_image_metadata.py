"""Remove text metadata from PNG and JPEG files, in place; pixels are untouched.

Blender writes render metadata into every image it saves: the path of the .blend (which
contains the user's folder name), date, camera, render time. Run this on any render before
publishing it:

    .venv\\Scripts\\python.exe scripts/strip_image_metadata.py <file or folder> ...

PNG: drops the tEXt, zTXt and iTXt chunks. JPEG: drops COM segments. Prints what changed.
"""

from __future__ import annotations

import struct
import sys
from pathlib import Path

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
PNG_TEXT_CHUNKS = {b"tEXt", b"zTXt", b"iTXt"}


def strip_png(data: bytes) -> bytes:
    if data[:8] != PNG_MAGIC:
        raise ValueError("not a PNG")
    out, pos = bytearray(PNG_MAGIC), 8
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        end = pos + 12 + length
        if kind not in PNG_TEXT_CHUNKS:
            out += data[pos:end]
        pos = end
    return bytes(out)


def strip_jpeg(data: bytes) -> bytes:
    if data[:2] != b"\xff\xd8":
        raise ValueError("not a JPEG")
    out, pos = bytearray(data[:2]), 2
    while pos < len(data) and data[pos] == 0xFF:
        marker = data[pos + 1]
        if marker == 0xDA:  # start of scan: the rest is image data
            break
        end = pos + 2 + struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if marker != 0xFE:  # COM
            out += data[pos:end]
        pos = end
    return bytes(out + data[pos:])


def strip_file(path: Path) -> bool:
    data = path.read_bytes()
    clean = strip_png(data) if path.suffix.lower() == ".png" else strip_jpeg(data)
    if clean != data:
        path.write_bytes(clean)
        return True
    return False


def main() -> None:
    paths = [Path(a) for a in sys.argv[1:]]
    if not paths:
        raise SystemExit(__doc__)
    files = [f for p in paths for f in (sorted(p.rglob("*")) if p.is_dir() else [p])
             if f.suffix.lower() in {".png", ".jpg", ".jpeg"}]
    changed = [f for f in files if strip_file(f)]
    for f in changed:
        print("stripped", f.as_posix())
    print(f"{len(changed)} of {len(files)} images changed")


if __name__ == "__main__":
    main()
