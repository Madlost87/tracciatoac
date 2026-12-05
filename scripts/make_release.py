"""Build the downloadable release: the track ready for Assetto Corsa and the Blender project.

    .venv\\Scripts\\python.exe scripts/make_release.py \
        --package build/mizzole-castagne/campione/actx_mizzole_castagne \
        --blend build/mizzole-castagne/campione/actx_mizzole_castagne.blend \
        --preview <render.png> --notice ATTRIBUZIONI.md --out release

Writes:

* ``<out>/<slug>.zip``: one top-level folder ``<slug>/`` to drop into
  ``<Assetto Corsa>/content/tracks/`` (or onto Content Manager). ``ui/preview.png`` is
  replaced by ``--preview`` when given, and the package manifest
  (``ac_track_exporter.json``) is rewritten with the new hashes; ``--notice`` files (the
  attributions required by the data licences) are copied into the track folder;
* ``<out>/blender/<slug>.blend.zip``: the self-contained .blend (textures packed) and the
  centreline JSON next to it (needed by scripts/render_kn5_views.py);
* ``<out>/SHA256SUMS.txt``.

Pure Python, no Blender needed. The build folder is never modified.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import struct
import tempfile
import zipfile
from pathlib import Path

MANIFEST = "ac_track_exporter.json"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def strip_png_text(data: bytes) -> bytes:
    """Drop tEXt/zTXt/iTXt chunks: Blender renders carry the local .blend path there."""
    out, pos = bytearray(data[:8]), 8
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        if kind not in (b"tEXt", b"zTXt", b"iTXt"):
            out += data[pos:pos + 12 + length]
        pos += 12 + length
    return bytes(out)


def zip_tree(folder: Path, target: Path) -> None:
    """Zip ``folder`` keeping its name as the single top-level entry (sorted, stable)."""
    target.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for path in sorted(p for p in folder.rglob("*") if p.is_file()):
            z.write(path, path.relative_to(folder.parent).as_posix())


def stage_package(package: Path, preview: Path | None, staging: Path, notices: list[Path] | None = None) -> Path:
    if not (package / MANIFEST).is_file():
        raise SystemExit(f"{package} is not a package built by ac_track_exporter (no {MANIFEST})")
    root = staging / package.name
    shutil.copytree(package, root)
    manifest = json.loads((root / MANIFEST).read_text(encoding="utf-8"))
    if preview is not None:
        data = preview.read_bytes()
        if data[:8] != PNG_MAGIC:
            raise SystemExit(f"{preview} is not a PNG")
        (root / "ui" / "preview.png").write_bytes(strip_png_text(data))
        manifest["placeholders"] = [p for p in manifest.get("placeholders", []) if p != "ui/preview.png"]
    for notice in notices or []:
        shutil.copyfile(notice, root / notice.name)
    manifest["files"] = {p.relative_to(root).as_posix(): sha256(p)
                         for p in sorted(root.rglob("*")) if p.is_file() and p.name != MANIFEST}
    (root / MANIFEST).write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return root


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--package", required=True, type=Path, help="built track folder (<slug>/)")
    parser.add_argument("--blend", type=Path, help="built .blend to publish next to the track")
    parser.add_argument("--preview", type=Path, help="PNG to use as ui/preview.png")
    parser.add_argument("--notice", nargs="*", type=Path, default=[],
                        help="files copied into the track folder (e.g. ATTRIBUZIONI.md)")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()

    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    slug = args.package.name
    written = []
    with tempfile.TemporaryDirectory() as tmp:
        root = stage_package(args.package, args.preview, Path(tmp), args.notice)
        track_zip = out / f"{slug}.zip"
        zip_tree(root, track_zip)
        written.append(track_zip)
    if args.blend is not None:
        blend_zip = out / "blender" / f"{slug}.blend.zip"
        blend_zip.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(blend_zip, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            z.write(args.blend, args.blend.name)
            for centerline in sorted(args.blend.parent.glob("*.centerline.json")):
                z.write(centerline, centerline.name)
        written.append(blend_zip)
    sums = out / "SHA256SUMS.txt"
    sums.write_text("".join(f"{sha256(p)}  {p.relative_to(out).as_posix()}\n" for p in written), encoding="utf-8")
    for p in written + [sums]:
        print(f"{p.relative_to(out).as_posix():45s} {p.stat().st_size / 2**20:7.1f} MB")


if __name__ == "__main__":
    main()
