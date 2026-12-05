"""Original procedural textures for roadside fences and street furniture (assets/props/).

Run with Blender (uses its numpy):
    blender --background --factory-startup --python-exit-code 2 \
        --python scripts/make_roadside_textures.py -- --out assets/props

Fences are alpha cutouts, one texture repeat per 2.5 m span, post at u = 0:
* fence_mesh_green.png   1024x512, 2.5 x 1.5 m: plastic-coated diamond wire mesh, T post.
* fence_panel_green.png  1024x512, 2.5 x 1.5 m: welded panels (vertical wires every 5 cm,
  horizontal every 20 cm, two V folds), square post.
* fence_bars_iron.png    1024x512, 2.5 x 1.2 m: vertical square bars with spear tops.
* fence_wood.png         1024x512: top half a chestnut rail fence (2 rails, 1.1 m), bottom
  half chestnut posts with three wires (1.25 m).
* roadside_props.png     512x512 opaque atlas for bins, signs, mirror, shrine, cabinets;
  regions listed in ``PROPS_REGIONS`` (pixels, top-left origin), mirrored in
  ``ac_track_exporter.addon.furniture_adapter``.

Everything is drawn here from simple shapes; no photographs or third-party artwork.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bootstrap import bootstrap, script_args  # noqa: E402

bootstrap()
from ac_track_exporter.track.props_atlas import REGIONS as PROPS_REGIONS  # noqa: E402
from ac_track_exporter.track.props_atlas import SWATCH_RGB as SWATCHES  # noqa: E402

RNG = np.random.default_rng(20261205)


def save(rgba: np.ndarray, path: Path) -> None:
    """``rgba`` is HxWx4, bottom row first (as Blender stores pixels), sRGB values 0..1."""
    h, w, _ = rgba.shape
    image = bpy.data.images.new(path.stem, width=w, height=h, alpha=True)
    image.pixels.foreach_set(np.clip(rgba, 0, 1).astype(np.float32).ravel())
    image.filepath_raw = str(path)
    image.file_format = "PNG"
    image.save()
    bpy.data.images.remove(image)
    print(f"wrote {path.name} {w}x{h}", flush=True)


def grid(w: int, h: int, width_m: float, height_m: float) -> tuple[np.ndarray, np.ndarray, float]:
    """Metre coordinates of texel centres, y up (row 0 = bottom); returns x, y, texel size."""
    x = (np.arange(w) + 0.5) / w * width_m
    y = (np.arange(h) + 0.5) / h * height_m
    xx, yy = np.meshgrid(x, y)
    return xx, yy, min(width_m / w, height_m / h)


def cover(distance: np.ndarray, half_width: float, texel: float) -> np.ndarray:
    """Anti-aliased coverage of a stroke given the distance to its centre line."""
    return np.clip((half_width - distance) / texel + 0.5, 0.0, 1.0)


def noise(shape: tuple[int, int], amount: float, smooth: int = 1) -> np.ndarray:
    n = RNG.normal(0.0, 1.0, shape)
    for _ in range(smooth):
        n = (n + np.roll(n, 1, 0) + np.roll(n, -1, 0) + np.roll(n, 1, 1) + np.roll(n, -1, 1)) / 5
    return 1.0 + amount * n / (n.std() + 1e-6)


def compose(layers: list[tuple[np.ndarray, tuple[float, float, float]]], shade: np.ndarray | None = None) -> np.ndarray:
    """Stack (coverage, colour) layers; transparent texels take the first layer's colour."""
    h, w = layers[0][0].shape
    rgb = np.empty((h, w, 3))
    rgb[:] = layers[0][1]
    alpha = np.zeros((h, w))
    for cov, colour in layers:
        rgb = rgb * (1 - cov[..., None]) + np.asarray(colour) * cov[..., None]
        alpha = np.maximum(alpha, cov)
    if shade is not None:
        rgb = rgb * shade[..., None]
    return np.concatenate([rgb, alpha[..., None]], axis=2)


def round_post(xx: np.ndarray, x0: float, x1: float) -> np.ndarray:
    """Cylinder shading across a post (lighter on the left, darker on the right)."""
    t = np.clip((xx - x0) / (x1 - x0), 0, 1)
    return 0.72 + 0.45 * np.sin(np.pi * t) ** 0.7 - 0.12 * t


def fence_mesh_green() -> np.ndarray:
    w, h, span, height = 1024, 512, 2.5, 1.5
    xx, yy, px = grid(w, h, span, height)
    a, b = 0.05, 0.065  # diamond 5 x 6.5 cm, periodic over the span (2.5 / 0.05 = 50)
    norm = np.hypot(1 / a, 1 / b)
    d1 = np.abs((xx / a + yy / b + 0.5) % 1.0 - 0.5) / norm
    d2 = np.abs((xx / a - yy / b + 0.5) % 1.0 - 0.5) / norm
    mesh = np.maximum(cover(d1, 0.0024, px), cover(d2, 0.0024, px)) * (yy < 1.47)
    wires = sum(cover(np.abs(yy - z), 0.0022, px) for z in (0.04, 0.74, 1.465))
    post = ((xx < 0.048) & (yy < 1.5)).astype(float)
    shade = noise((h, w), 0.05) * np.where(post > 0, round_post(xx, 0.0, 0.048), 1.0)
    green, dark = (0.21, 0.40, 0.23), (0.15, 0.30, 0.17)
    return compose([(np.maximum(mesh, np.clip(wires, 0, 1)), green), (post, dark)], shade)


def fence_panel_green() -> np.ndarray:
    w, h, span, height = 1024, 512, 2.5, 1.5
    xx, yy, px = grid(w, h, span, height)
    verticals = cover(np.abs((xx + 0.025) % 0.05 - 0.025), 0.0022, px)
    rows = np.arange(0.03, 1.46, 0.2)
    horizontals = sum(cover(np.abs(yy - z), 0.0024, px) for z in rows)
    folds = sum(cover(np.abs(yy - z), 0.0026, px) for z in (0.36, 0.40, 1.04, 1.08))
    # spikes: vertical wires stop 2.5 cm above the top horizontal at alternating heights
    top = np.where(((xx / 0.05).astype(int) % 2) == 0, 1.5, 1.47)
    verticals = verticals * (yy < top) * (yy > 0.02)
    post = ((xx < 0.06) & (yy < 1.5)).astype(float)
    clamps = sum(((xx < 0.075) & (np.abs(yy - z) < 0.025)).astype(float) for z in (0.25, 0.75, 1.25))
    wire = np.clip(verticals + horizontals + folds, 0, 1)
    shade = noise((h, w), 0.04) * np.where(post > 0, round_post(xx, 0.0, 0.06), 1.0)
    shade = shade * (1 - 0.18 * np.clip(folds, 0, 1))
    green, dark = (0.19, 0.34, 0.24), (0.14, 0.27, 0.19)
    return compose([(wire, green), (np.clip(post + clamps, 0, 1), dark)], shade)


def fence_bars_iron() -> np.ndarray:
    w, h, span, height = 1024, 512, 2.5, 1.2
    xx, yy, px = grid(w, h, span, height)
    pitch, half = 0.125, 0.009  # 20 square bars per span
    local = (xx + pitch / 2) % pitch - pitch / 2
    bars = cover(np.abs(local), half, px) * (yy > 0.05) * (yy < 1.15)
    spear = (np.abs(local) < np.clip((1.2 - yy) * 0.45, 0, 0.018)) & (yy >= 1.13) & (yy < 1.2)
    rails = ((np.abs(yy - 1.10) < 0.022) | (np.abs(yy - 0.08) < 0.022)).astype(float)
    post = ((xx < 0.05) & (yy < 1.2)).astype(float)
    cap = ((xx < 0.065) & (yy > 1.17)).astype(float)
    metal = np.clip(bars + spear + rails, 0, 1)
    rust = np.clip(noise((h, w), 1.0, smooth=6) - 1.6, 0, 1)
    shade = noise((h, w), 0.06) * np.where(post > 0, round_post(xx, 0.0, 0.05), 1.0)
    out = compose([(metal, (0.17, 0.165, 0.16)), (np.clip(post + cap, 0, 1), (0.14, 0.135, 0.13))], shade)
    out[..., :3] = out[..., :3] * (1 - 0.4 * rust[..., None]) + np.array((0.33, 0.21, 0.14)) * 0.4 * rust[..., None]
    return out


def fence_wood() -> np.ndarray:
    w, h = 1024, 512
    out = np.zeros((h, w, 4))
    span = 2.5
    grain = noise((h, w), 0.10, smooth=0)
    grain = grain * (1 + 0.08 * np.sin(np.linspace(0, 90, w))[None, :])
    wood = (0.40, 0.31, 0.22)
    grey = (0.47, 0.42, 0.36)
    # top half: rail fence, 1.1 m in 256 rows (rows 256..511)
    xx, yy, px = grid(w, 256, span, 1.16)
    post = (np.abs(xx - 0.08) < 0.06) & (yy < 1.1 - np.clip(np.abs(xx - 0.08) - 0.0, 0, 1) * 1.2)
    rails = (np.abs(yy - 0.45) < 0.05) | (np.abs(yy - 0.90) < 0.05)
    across = np.clip((yy - np.where(yy > 0.67, 0.9, 0.45)) / 0.05, -1, 1)
    rail_shade = np.where(rails, 0.78 + 0.32 * np.cos(across * 1.3), 1.0)
    post_shade = np.where(post, round_post(xx, 0.02, 0.14), 1.0)
    layer = compose([(rails.astype(float), grey), (post.astype(float), wood)], rail_shade * post_shade)
    layer[:2, :, 3] = 0
    layer[-3:, :, 3] = 0
    out[256:] = layer
    # bottom half: posts and three wires, 1.25 m in 256 rows (rows 0..255)
    xx, yy, px = grid(w, 256, span, 1.30)
    post = (np.abs(xx - 0.07) < 0.05) & (yy < 1.25 - np.clip(np.abs(xx - 0.07), 0, 1) * 0.6)
    t = xx / span
    wires = sum(cover(np.abs(yy - (z - 0.025 * 4 * t * (1 - t))), 0.0028, px) for z in (0.35, 0.70, 1.05))
    post_shade = np.where(post, round_post(xx, 0.02, 0.12), 1.0)
    layer = compose([(np.clip(wires, 0, 1), (0.55, 0.56, 0.55)), (post.astype(float), wood)], post_shade)
    layer[-3:, :, 3] = 0
    out[:256] = layer
    out[..., :3] *= grain[..., None]
    return out


# ------------------------------------------------------------------ props atlas
FONT = {  # 5 x 7, rows top to bottom
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
}

def text(img: np.ndarray, label: str, box: tuple[int, int, int, int], colour: tuple[float, float, float]) -> None:
    """Block letters centred in ``box`` (top-left origin). ``È`` is E with an accent."""
    x0, y0, x1, y1 = box
    n = len(label)
    cell = min((x1 - x0) / (n * 6 - 1), (y1 - y0) / 9)
    width = (n * 6 - 1) * cell
    left = x0 + ((x1 - x0) - width) / 2
    top = y0 + ((y1 - y0) - 7 * cell) / 2 + cell
    for k, ch in enumerate(label):
        glyph = FONT["E" if ch == "È" else ch]
        for r, row in enumerate(glyph):
            for c, bit in enumerate(row):
                if bit == "1":
                    gx, gy = left + (k * 6 + c) * cell, top + r * cell
                    img[int(gy):int(gy + cell + 0.5), int(gx):int(gx + cell + 0.5)] = colour
        if ch == "È":  # grave accent: two cells stepping down to the right
            for dx, dy in ((1.3, -2.0), (2.3, -1.2)):
                gx, gy = left + (k * 6 + dx) * cell, top + dy * cell
                img[int(gy):int(gy + cell), int(gx):int(gx + cell + 0.5)] = colour


def props_atlas() -> np.ndarray:
    size = 512
    img = np.ones((size, size, 3)) * 0.5
    yy, xx = np.mgrid[0:size, 0:size] + 0.5  # top-left origin

    def region(name: str) -> tuple[int, int, int, int]:
        return PROPS_REGIONS[name]

    def fill(name: str, colour: tuple[float, float, float]) -> None:
        x0, y0, x1, y1 = region(name)
        img[y0:y1, x0:x1] = colour

    for i, colour in enumerate(SWATCHES):
        x0, y0 = (i % 8) * 32, (i // 8) * 32
        img[y0:y0 + 32, x0:x0 + 32] = colour

    # warning triangle, curve to the right: vertices (320,6) (262,106) (378,106)
    x0, y0, x1, y1 = region("warning_curve")
    img[y0:y1, x0:x1] = (0.88, 0.88, 0.86)
    lx, ly = xx[y0:y1, x0:x1] - 320, yy[y0:y1, x0:x1] - 6
    inside = lambda m: (ly >= m) & (ly <= 100 - m) & (np.abs(lx) <= (ly - m) * 0.58 + m * 0.2)  # noqa: E731
    sub = img[y0:y1, x0:x1]
    sub[inside(0)] = (0.72, 0.10, 0.10)
    sub[inside(13)] = (0.92, 0.92, 0.90)
    # quarter arc from the bottom left bending right, arrow head pointing right
    curve = (np.abs(np.hypot(lx - 10, ly - 78) - 26) < 4.5) & (lx < 10) & (ly < 78)
    stem = (np.abs(lx + 16) < 4.5) & (ly >= 76) & (ly < 84)
    head = (lx >= 8) & (lx < 22) & (np.abs(ly - 52) < (22 - lx) * 0.75)
    sub[(curve | stem | head) & inside(16)] = (0.08, 0.08, 0.08)

    # blue direction sign with arrow and bars standing in for place names
    x0, y0, x1, y1 = region("direction_blue")
    sub = img[y0:y1, x0:x1]
    sub[:] = (0.92, 0.92, 0.92)
    sub[4:-4, 4:-4] = (0.12, 0.30, 0.62)
    sub[20:28, 14:44] = (0.92, 0.92, 0.92)
    sub[46:54, 14:70] = (0.92, 0.92, 0.92)
    sub[84:92, 50:112] = (0.92, 0.92, 0.92)
    sub[16:64, 88:96] = (0.92, 0.92, 0.92)  # arrow shaft up
    ay, ax = np.mgrid[0:24, 0:40]
    tri = np.abs(ax - 20) < (ay * 0.85)
    sub[6:30, 72:112][tri] = (0.92, 0.92, 0.92)
    sub[86:94, 14:40] = (0.92, 0.92, 0.92)  # arrow left
    ay, ax = np.mgrid[0:28, 0:16]
    tri = np.abs(ay - 14) < (ax * 0.9)
    sub[76:104, 6:22][tri] = (0.92, 0.92, 0.92)

    # place-name signs: white, black border, black letters; the end sign has a red bar
    for name, label, end in (("place_castagne", "CASTAGNÈ", False), ("place_bisano", "BISANO", False),
                             ("place_mizzole_end", "MIZZOLE", True)):
        x0, y0, x1, y1 = region(name)
        sub = img[y0:y1, x0:x1]
        sub[:] = (0.10, 0.10, 0.10)
        sub[5:-5, 5:-5] = (0.92, 0.92, 0.90)
        text(img, label, (x0 + 16, y0 + 12, x1 - 16, y1 - 10), (0.10, 0.10, 0.10))
        if end:
            ly, lx = np.mgrid[0:y1 - y0, 0:x1 - x0]
            bar = np.abs((ly - (y1 - y0) / 2) * 4.0 + (lx - (x1 - x0) / 2) * 0.25) < 7
            sub[bar & (ly > 5) & (ly < y1 - y0 - 5) & (lx > 5) & (lx < x1 - x0 - 5)] = (0.75, 0.12, 0.12)

    # convex traffic mirror: orange-red rim, sky and road in a curved reflection
    x0, y0, x1, y1 = region("mirror")
    sub = img[y0:y1, x0:x1]
    ly, lx = np.mgrid[0:128, 0:128] + 0.5
    r = np.hypot(lx - 64, ly - 64)
    horizon = 58 + 0.004 * (lx - 64) ** 2
    sky = np.clip(1 - ly / 64, 0, 1)
    sub[:] = (0.86, 0.38, 0.13)
    glass = r < 54
    sky_rgb = (0.62, 0.74, 0.86) + sky[..., None] * np.array((0.1, 0.08, 0.06))
    road = (np.abs(lx - 64) < (ly - horizon) * 0.8)[..., None]
    reflection = np.where((ly < horizon)[..., None], sky_rgb, np.where(road, (0.33, 0.33, 0.34), (0.34, 0.45, 0.25)))
    sub[glass] = reflection[glass]
    sub[(r > 54) & (r < 57)] = (0.20, 0.20, 0.20)

    # votive shrine front: cream plaster, arched niche, painted figure
    x0, y0, x1, y1 = region("shrine_front")
    sub = img[y0:y1, x0:x1]
    h_, w_ = y1 - y0, x1 - x0
    ly, lx = np.mgrid[0:h_, 0:w_] + 0.5
    sub[:] = (0.86, 0.80, 0.68)
    sub[:] = sub * noise((h_, w_), 0.04, smooth=2)[..., None]
    niche = ((np.abs(lx - 64) < 34) & (ly > 70) & (ly < 160)) | (np.hypot(lx - 64, ly - 70) < 34)
    sub[niche] = (0.18, 0.26, 0.48)
    robe = (np.abs(lx - 64) < (ly - 72) * 0.32 + 6) & (ly > 72) & (ly < 156)
    sub[robe & niche] = (0.86, 0.86, 0.90)
    sub[(np.hypot(lx - 64, ly - 66) < 9) & niche] = (0.88, 0.74, 0.60)
    sub[(np.abs(np.hypot(lx - 64, ly - 64) - 15) < 1.6) & niche] = (0.86, 0.72, 0.25)
    sub[160:166, 22:106] = (0.62, 0.60, 0.56)  # sill
    sub[176:186, 40:88] = (0.75, 0.15, 0.18)  # flowers
    sub[172:178, 46:82] = (0.20, 0.42, 0.18)

    # bench slats
    x0, y0, x1, y1 = region("wood_slats")
    sub = img[y0:y1, x0:x1]
    sub[:] = (0.47, 0.34, 0.21)
    sub[:] = sub * noise((y1 - y0, x1 - x0), 0.10, smooth=0)[..., None]
    for k in range(4):
        sub[k * 16 + 13:k * 16 + 16] = (0.22, 0.16, 0.10)

    # utility cabinet front
    x0, y0, x1, y1 = region("cabinet_front")
    sub = img[y0:y1, x0:x1]
    sub[:] = (0.73, 0.73, 0.70)
    sub[:] = sub * noise((y1 - y0, x1 - x0), 0.03, smooth=2)[..., None]
    sub[:, 62:65] = (0.42, 0.42, 0.40)
    sub[:4] = sub[-4:] = (0.55, 0.55, 0.52)
    sub[60:76, 54:58] = sub[60:76, 70:74] = (0.25, 0.25, 0.25)
    for k in range(5):
        sub[14 + k * 6:16 + k * 6, 14:48] = (0.48, 0.48, 0.46)
        sub[14 + k * 6:16 + k * 6, 80:114] = (0.48, 0.48, 0.46)
    ty, tx = np.mgrid[0:18, 0:20]
    sub[40:58, 22:42][np.abs(tx - 10) < ty * 0.6] = (0.92, 0.78, 0.10)

    # pole bin wrap: brown with two red-white reflective bands
    x0, y0, x1, y1 = region("pole_bin")
    sub = img[y0:y1, x0:x1]
    sub[:] = (0.36, 0.23, 0.14)
    ly, lx = np.mgrid[0:y1 - y0, 0:x1 - x0]
    band = (ly > 18) & (ly < 34)
    stripes = ((lx + ly) // 8) % 2 == 0
    sub[band & stripes] = (0.80, 0.14, 0.12)
    sub[band & ~stripes] = (0.92, 0.92, 0.90)
    sub[:4] = (0.20, 0.13, 0.08)

    # side-loading dumpster: grey body, lid, reflective corner stripes, logo patch
    x0, y0, x1, y1 = region("dumpster_side")
    sub = img[y0:y1, x0:x1]
    sub[:] = (0.52, 0.54, 0.53)
    sub[:] = sub * noise((y1 - y0, x1 - x0), 0.04, smooth=3)[..., None]
    sub[:22] = (0.33, 0.35, 0.34)
    sub[22:25] = (0.20, 0.20, 0.20)
    ly, lx = np.mgrid[0:y1 - y0, 0:x1 - x0]
    for cx in (6, 236):
        zone = (lx >= cx) & (lx < cx + 14) & (ly > 30) & (ly < 110)
        sub[zone & (((ly // 10) % 2) == 0)] = (0.80, 0.15, 0.12)
        sub[zone & (((ly // 10) % 2) == 1)] = (0.92, 0.92, 0.90)
    sub[50:86, 96:160] = (0.62, 0.66, 0.64)
    sub[58:78, 104:116] = (0.25, 0.45, 0.28)
    sub[112:128] = (0.22, 0.23, 0.23)

    # pedestrian crossing sign: blue square, white triangle, black walker on stripes
    x0, y0, x1, y1 = region("pedestrian_sign")
    sub = img[y0:y1, x0:x1]
    sub[:] = (0.92, 0.92, 0.92)
    sub[4:-4, 4:-4] = (0.12, 0.30, 0.62)
    ly, lx = np.mgrid[0:128, 0:128] + 0.5
    tri = (ly > 18) & (ly < 108) & (np.abs(lx - 64) < (ly - 18) * 0.6)
    sub[tri] = (0.95, 0.95, 0.95)
    walker = ((np.hypot(lx - 66, ly - 46) < 6) | ((np.abs(lx - 64 - (ly - 54) * 0.1) < 4) & (ly > 52) & (ly < 78))
              | ((np.abs(lx - 64 + (ly - 78) * 0.45) < 3) & (ly > 76) & (ly < 98))
              | ((np.abs(lx - 66 - (ly - 78) * 0.5) < 3) & (ly > 76) & (ly < 98)))
    sub[walker & tri] = (0.08, 0.08, 0.08)
    for k in range(4):
        sub[100:104, 30 + k * 18:40 + k * 18][tri[100:104, 30 + k * 18:40 + k * 18]] = (0.08, 0.08, 0.08)

    # glass bell wrap: bottle green, white label band, dark openings near the top
    x0, y0, x1, y1 = region("glass_bell")
    sub = img[y0:y1, x0:x1]
    sub[:] = (0.15, 0.40, 0.21)
    sub[:] = sub * noise((y1 - y0, x1 - x0), 0.05, smooth=3)[..., None]
    sub[56:76] = (0.90, 0.90, 0.88)
    sub[62:70, 20:108] = (0.20, 0.45, 0.25)
    ly, lx = np.mgrid[0:128, 0:128] + 0.5
    for cx in (32, 96):
        sub[np.hypot(lx - cx, ly - 24) < 10] = (0.06, 0.08, 0.06)

    # galvanised metal for lamp posts and sign backs
    x0, y0, x1, y1 = region("metal")
    sub = img[y0:y1, x0:x1]
    sub[:] = (0.60, 0.61, 0.60)
    sub[:] = sub * noise((y1 - y0, x1 - x0), 0.05, smooth=1)[..., None]
    sub[:] *= np.linspace(0.75, 1.1, x1 - x0)[None, :, None]

    # generic danger triangle ("!"), 64 px: vertices (160,451) (131,501) (189,501)
    x0, y0, x1, y1 = region("warning_generic")
    sub = img[y0:y1, x0:x1]
    sub[:] = (0.88, 0.88, 0.86)
    ly, lx = np.mgrid[0:64, 0:64] + 0.5
    ly, lx = ly - 3, lx - 32
    tri = lambda m: (ly >= m) & (ly <= 50 - m) & (np.abs(lx) <= (ly - m) * 0.58 + m * 0.2)  # noqa: E731
    sub[tri(0)] = (0.72, 0.10, 0.10)
    sub[tri(7)] = (0.92, 0.92, 0.90)
    sub[(np.abs(lx) < 2.6) & (ly > 17) & (ly < 34)] = (0.08, 0.08, 0.08)
    sub[(np.abs(lx) < 2.6) & (ly > 37) & (ly < 41.5)] = (0.08, 0.08, 0.08)

    rgba = np.concatenate([img, np.ones((size, size, 1))], axis=2)
    return rgba[::-1]  # bottom row first


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="assets/props")
    args = parser.parse_args(script_args())
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    save(fence_mesh_green(), out / "fence_mesh_green.png")
    save(fence_panel_green(), out / "fence_panel_green.png")
    save(fence_bars_iron(), out / "fence_bars_iron.png")
    save(fence_wood(), out / "fence_wood.png")
    save(props_atlas(), out / "roadside_props.png")


if __name__ == "__main__":
    main()
