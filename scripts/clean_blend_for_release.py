"""Save a copy of a .blend without local paths, ready to publish.

Blender stores absolute paths in a .blend: packed images keep the path they were loaded
from (often a temp folder under the user's profile), libraries and the render output keep
theirs, and the file header records where the file itself was saved. This script packs
every image, rewrites those paths as neutral relative ones and saves a copy.

    blender --background --factory-startup --python-exit-code 2 \
        --python scripts/clean_blend_for_release.py -- --input <file.blend> --out <copy.blend> [--forbid TEXT ...]

Save the copy into a folder whose own path is neutral (the header keeps it), for example
a drive letter mapped with ``subst``. ``--forbid`` strings (e.g. the user name) are searched
in the saved bytes and the script fails if any is still there. The input is never modified.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bootstrap import script_args  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--forbid", nargs="*", default=[])
    args = parser.parse_args(script_args())
    out = Path(args.out).absolute()  # not resolve(): a subst drive must stay as written
    if out.resolve() == Path(args.input).resolve():
        raise SystemExit("--out must differ from the input file")
    # The saved UI (file browsers, last operator settings) remembers local folders: load
    # only the data and keep the neutral UI of this --factory-startup session.
    bpy.ops.wm.open_mainfile(filepath=str(Path(args.input).resolve()), load_ui=False)

    for image in bpy.data.images:
        if image.source not in {"FILE", "SEQUENCE", "TILED"}:
            continue
        if not image.packed_file:
            image.pack()
        name = Path(image.filepath_raw.replace("\\", "/")).name or f"{image.name}.png"
        image.filepath_raw = f"//textures/{name}"
    for library in bpy.data.libraries:
        library.filepath = f"//{Path(library.filepath.replace(chr(92), '/')).name}"
    for scene in bpy.data.scenes:
        scene.render.filepath = "//render/"
    for text in list(bpy.data.texts):
        bpy.data.texts.remove(text)

    bpy.ops.wm.save_as_mainfile(filepath=str(out), copy=True, compress=False, relative_remap=False)
    data = bytearray(out.read_bytes())
    # Blender itself writes its default file-browser folder (the user's Documents) into the
    # window-manager data. Blank any remaining NUL-terminated string holding a forbidden
    # text: the file is saved uncompressed, so this is a plain in-place edit of a C string.
    lowered = bytes(data).lower()
    for text in args.forbid:
        needle, start = text.encode("utf-8").lower(), 0
        while (hit := lowered.find(needle, start)) >= 0:
            left = lowered.rfind(b"\0", 0, hit) + 1
            right = lowered.find(b"\0", hit)
            data[left:right] = bytes(right - left)
            start = right
    out.write_bytes(data)
    bpy.ops.wm.open_mainfile(filepath=str(out), load_ui=False)  # must still load
    leaks = [s for s in args.forbid if s.encode("utf-8").lower() in bytes(data).lower()]
    if leaks:
        raise SystemExit(f"{out}: still contains {leaks}")
    print(f"CLEAN {out} ({len(data) / 2**20:.1f} MB, {len(bpy.data.images)} images packed)")


if __name__ == "__main__":
    main()
