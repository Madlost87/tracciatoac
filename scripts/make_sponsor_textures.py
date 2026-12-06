"""Blender: build the sponsor banner textures in assets/sponsors/ from the sponsors' images.

The source images are not in the repository (the MD banner photo shows people): pass the
folder that holds them. Only the lettering of the MD banner and the two logos are used.

    blender --background --factory-startup --python scripts/make_sponsor_textures.py -- --src <folder>

<folder>/md_banner.png    MD banner: magenta block with "Carrozzeria Autofficina Revisioni"
<folder>/md_logo.png      MD diamond logo on white
<folder>/sempre_se.png    Gruppo Sempre Se' round logo on yellow

Output (power-of-two PNG): sponsor_md_banner.png (1024 x 512, banner 2:1),
sponsor_sempre_se.png (1024 x 512, banner 2:1), sponsor_md_logo.png (512 x 512, square board).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import bpy
import numpy as np

OUT = Path(__file__).resolve().parents[1] / "assets" / "sponsors"
MAGENTA = np.array([0.86, 0.0, 0.49])


def load(path: Path) -> np.ndarray:
    """RGB rows top to bottom."""
    img = bpy.data.images.load(str(path))
    w, h = img.size
    a = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, :3]
    bpy.data.images.remove(img)
    return a


def resize(a: np.ndarray, w: int, h: int) -> np.ndarray:
    """Bilinear resample."""
    sh, sw, _ = a.shape
    ys = np.clip((np.arange(h) + 0.5) * sh / h - 0.5, 0, sh - 1)
    xs = np.clip((np.arange(w) + 0.5) * sw / w - 0.5, 0, sw - 1)
    y0, x0 = np.floor(ys).astype(int), np.floor(xs).astype(int)
    y1, x1 = np.minimum(y0 + 1, sh - 1), np.minimum(x0 + 1, sw - 1)
    fy, fx = (ys - y0)[:, None, None], (xs - x0)[None, :, None]
    top = a[y0][:, x0] * (1 - fx) + a[y0][:, x1] * fx
    bottom = a[y1][:, x0] * (1 - fx) + a[y1][:, x1] * fx
    return top * (1 - fy) + bottom * fy


def paste(canvas: np.ndarray, a: np.ndarray, x: int, y: int) -> None:
    h, w, _ = a.shape
    canvas[y:y + h, x:x + w] = a


def fit(a: np.ndarray, height: int) -> np.ndarray:
    return resize(a, round(a.shape[1] * height / a.shape[0]), height)


def save(canvas: np.ndarray, name: str) -> None:
    h, w, _ = canvas.shape
    img = bpy.data.images.new(name, width=w, height=h)
    rgba = np.concatenate([np.clip(canvas[::-1], 0, 1), np.ones((h, w, 1))], axis=2)
    img.pixels.foreach_set(rgba.astype(np.float32).ravel())
    img.filepath_raw = str(OUT / name)
    img.file_format = "PNG"
    img.save()
    print("wrote", name, w, h)


def border(canvas: np.ndarray, colour: np.ndarray, px: int) -> None:
    canvas[:px], canvas[-px:], canvas[:, :px], canvas[:, -px:] = colour, colour, colour, colour


def main(src: Path) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    logo = load(src / "md_logo.png")
    white = np.ones(3)

    # MD banner: clean white lettering on flat magenta (left), the diamond logo on white (right)
    banner = load(src / "md_banner.png")
    text = banner[22:258, 18:292]
    ink = np.clip((text[..., 1:2] - 0.15) / 0.75, 0, 1)  # magenta has no green, the letters are white
    # the white diagonal of the original (towards the photo) is not lettering
    ink[212:] = 0
    ink[160:, 205:] = 0
    text = MAGENTA * (1 - ink) + white * ink
    canvas = np.ones((512, 1024, 3)) * white
    canvas[:, :600] = MAGENTA
    lettering = fit(text, 420)
    paste(canvas, lettering, (600 - lettering.shape[1]) // 2, 46)
    mark = fit(logo, 430)
    paste(canvas, mark, 600 + (424 - mark.shape[1]) // 2, 41)
    border(canvas, MAGENTA, 10)
    save(canvas, "sponsor_md_banner.png")

    # MD square board
    canvas = np.ones((512, 512, 3)) * white
    mark = fit(logo, 450)
    paste(canvas, mark, (512 - mark.shape[1]) // 2, 31)
    border(canvas, MAGENTA, 8)
    save(canvas, "sponsor_md_logo.png")

    # Gruppo Sempre Se': the round logo twice on its own yellow
    sempre = load(src / "sempre_se.png")
    edge = np.concatenate([sempre[:4].reshape(-1, 3), sempre[-4:].reshape(-1, 3),
                           sempre[:, :4].reshape(-1, 3), sempre[:, -4:].reshape(-1, 3)])
    yellow = np.median(edge, axis=0)
    canvas = np.ones((512, 1024, 3)) * yellow
    mark = fit(sempre, 470)
    for cx in (256, 768):
        paste(canvas, mark, cx - mark.shape[1] // 2, 21)
    border(canvas, np.array([0.18, 0.16, 0.45]), 10)
    save(canvas, "sponsor_sempre_se.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--src", type=Path, required=True)
    main(parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []).src)
