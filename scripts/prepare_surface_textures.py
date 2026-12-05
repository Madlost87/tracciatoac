"""Build large, non-repeating-looking surface textures from CC0 Poly Haven sources.

Run with Blender (uses its numpy):
    blender --background --factory-startup --python-exit-code 2 \
        --python scripts/prepare_surface_textures.py -- \
        --textures <track-sources>/textures/polyhaven --out assets/surfaces

Outputs (PNG, seamless):
* road_provincial.png / road_village.png: 1024 (across the carriageway) x 2048 (16 m along).
  Mapped with road-aligned UVs: u = 0..1 edge to edge, v = metres / 16. Patch synthesis
  ("texture bombing" with soft weights) from the photographed asphalt, then wheel paths,
  lane-centre oil, dusty edges, sealed cracks and low-frequency tone variation.
* meadow_large.png: 2048^2 = 16 m of ground, from the baked meadow tile plus sparse grass
  and soil patches, with seamless macro variation.
* verge_strip.png: 512 (across the 0.6 m shoulder) x 1024 (8 m along): gravel and dust at
  the asphalt edge fading into grass.
* drystone_wall.png: 1024^2 dry stone wall (2 m), road_paint.png: worn white paint.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bootstrap import script_args  # noqa: E402


def load(path: Path) -> np.ndarray:
    image = bpy.data.images.load(str(path))
    w, h = image.size
    px = np.array(image.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, :3].copy()
    if image.is_float:  # 16-bit PNGs come back as linear floats: back to sRGB display values
        px = np.where(px <= 0.0031308, px * 12.92, 1.055 * np.power(np.clip(px, 0, None), 1 / 2.4) - 0.055)
    bpy.data.images.remove(image)
    return px.astype(np.float32)


def grey(px: np.ndarray, chroma: float, mean: float) -> np.ndarray:
    """Asphalt is grey: keep a little of the source's colour, set the average brightness."""
    lum = px.mean(axis=2, keepdims=True)
    out = lum + (px - lum) * chroma
    return out * (mean / out.mean())


def save(px: np.ndarray, path: Path) -> None:
    h, w = px.shape[:2]
    rgba = np.concatenate([np.clip(px, 0, 1), np.ones((h, w, 1))], axis=2).astype(np.float32)
    image = bpy.data.images.new(path.stem, width=w, height=h, alpha=False)
    image.pixels.foreach_set(rgba[::-1].ravel())
    image.filepath_raw = str(path)
    image.file_format = "PNG"
    image.save()
    bpy.data.images.remove(image)
    print(f"wrote {path.name} {w}x{h}", flush=True)


def resize(px: np.ndarray, h: int, w: int) -> np.ndarray:
    """Area-average / bilinear resize with wrap-around (sources are tileable)."""
    sh, sw = px.shape[:2]
    ys = (np.arange(h) + 0.5) * sh / h - 0.5
    xs = (np.arange(w) + 0.5) * sw / w - 0.5
    if sh > h:  # pre-blur to avoid aliasing when shrinking
        k = int(sh / h)
        px = sum(np.roll(px, (dy, dx), axis=(0, 1)) for dy in range(k) for dx in range(k)) / (k * k)
    y0, x0 = np.floor(ys).astype(int), np.floor(xs).astype(int)
    fy, fx = (ys - y0)[:, None, None], (xs - x0)[None, :, None]
    a = px[np.ix_(y0 % sh, x0 % sw)]
    b = px[np.ix_(y0 % sh, (x0 + 1) % sw)]
    c = px[np.ix_((y0 + 1) % sh, x0 % sw)]
    d = px[np.ix_((y0 + 1) % sh, (x0 + 1) % sw)]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def periodic_noise(h: int, w: int, rng: np.random.Generator, octaves: tuple[int, ...]) -> np.ndarray:
    """Seamless value noise in [-1, 1] built from random integer-frequency waves."""
    y = np.arange(h)[:, None] / h * math.tau
    x = np.arange(w)[None, :] / w * math.tau
    out = np.zeros((h, w), np.float32)
    total = 0.0
    for f in octaves:
        amp = 1.0 / f
        for _ in range(6):
            fy, fx = rng.integers(-f, f + 1), rng.integers(-f, f + 1)
            if fy == 0 and fx == 0:
                continue
            out += amp * np.sin(fy * y + fx * x + rng.uniform(0, math.tau)).astype(np.float32)
            total += amp
    return out / max(total, 1e-6) * 2.2


def bomb(sources: list[np.ndarray], h: int, w: int, patch: int, rng: np.random.Generator,
         choose=None) -> np.ndarray:
    """Seamless patch synthesis: random source crops, soft-weighted, wrapped on a torus."""
    acc = np.zeros((h, w, 3), np.float32)
    wsum = np.zeros((h, w, 1), np.float32)
    t = np.linspace(0, math.pi, patch, dtype=np.float32)
    window = (np.sin(t)[:, None] * np.sin(t)[None, :]) ** 3 + 1e-4
    step = patch // 3
    for gy in range(0, h, step):
        for gx in range(0, w, step):
            y, x = gy + rng.integers(-step // 2, step // 2), gx + rng.integers(-step // 2, step // 2)
            k = choose(y % h, x % w) if choose else rng.integers(len(sources))
            src = sources[k]
            sy, sx = rng.integers(src.shape[0]), rng.integers(src.shape[1])
            crop = src[np.ix_((sy + np.arange(patch)) % src.shape[0], (sx + np.arange(patch)) % src.shape[1])]
            if rng.random() < 0.5:
                crop = crop[:, ::-1]
            rows, cols = (y + np.arange(patch)) % h, (x + np.arange(patch)) % w
            acc[np.ix_(rows, cols)] += crop * window[..., None]
            wsum[np.ix_(rows, cols)] += window[..., None]
    out = acc / wsum
    # soft averaging lowers fine contrast: restore it on the high frequencies only, so the
    # blend zones do not turn into blotches
    low = out
    for axis in (0, 1):
        low = sum(np.roll(low, s, axis=axis) for s in range(-6, 7)) / 13
    fine = out - low
    ref = np.concatenate([s.reshape(-1, 3) for s in sources]).std(0)
    gain = np.clip(ref / (out.reshape(-1, 3).std(0) + 1e-5), 1.0, 1.35)
    return low + fine * gain


def road(srcs: list[np.ndarray], width_m: float, rng: np.random.Generator, tone: float,
         wear: float) -> np.ndarray:
    H, W, length = 2048, 1024, 16.0
    src_m = 3.0  # metres covered by one Poly Haven 2k asphalt texture (approx.)
    px_per_m = H / length
    # anisotropic: v holds 128 px/m, u holds W / width_m px/m
    tiles = [resize(s, int(src_m * px_per_m), int(src_m * W / width_m)) for s in srcs]
    out = bomb(tiles + [t[::-1].copy() for t in tiles], H, W, 192, rng)
    u = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    lum = out.mean(axis=2, keepdims=True)
    # low-frequency tone variation along the road (seamless over 16 m)
    macro = periodic_noise(H, W, rng, (1, 2, 3))[..., None]
    out *= 1 + 0.05 * macro
    # wheel paths: polished, slightly darker and smoother (two lanes, or one for lanes < 5 m)
    paths = (0.2, 0.36, 0.64, 0.8) if width_m > 5 else (0.3, 0.7)
    band = sum(np.exp(-((u - c) / 0.045) ** 2) for c in paths)[..., None]
    smooth = (out + np.roll(out, 1, 0) + np.roll(out, -1, 0) + np.roll(out, 1, 1) + np.roll(out, -1, 1)) / 5
    out = out * (1 - 0.5 * band * wear) + smooth * 0.5 * band * wear
    out *= 1 - 0.07 * wear * band
    # oil and rubber line in the middle of each lane
    centres = (0.28, 0.72) if width_m > 5 else (0.5,)
    oil = sum(np.exp(-((u - c) / 0.03) ** 2) for c in centres)[..., None]
    out *= 1 - 0.06 * wear * oil * (0.6 + 0.4 * periodic_noise(H, W, rng, (4, 9))[..., None])
    # dusty, lighter, slightly brown edges where nobody drives
    edge = (np.clip(1 - u / 0.07, 0, 1) + np.clip((u - 0.93) / 0.07, 0, 1))[..., None]
    dust = np.array((1.10, 1.06, 0.96), np.float32)
    out = out * (1 - 0.6 * edge) + (lum * dust * 1.12) * 0.6 * edge
    # sealed cracks ("tar snakes"): dark, smooth, wandering lines
    cracks = np.zeros((H, W), np.float32)
    for _ in range(int(5 * wear) + 2):
        x = rng.uniform(0.15, 0.85) * W
        y = rng.uniform(0, H)
        length_px = rng.uniform(250, 1100)
        heading = rng.normal(0, 0.12) if rng.random() < 0.75 else rng.uniform(1.35, 1.75)
        base = heading
        thick = rng.uniform(1.0, 2.2)
        for _step in range(int(length_px)):
            heading += rng.normal(0, 0.05) + 0.08 * (base - heading)  # jagged, but keeps its course
            y += math.cos(heading)
            x += math.sin(heading) * W / H * 2
            yy, xx = int(y) % H, int(x) % W
            r = int(thick)
            cracks[max(0, yy - r):yy + r + 1, max(0, xx - r):min(W, xx + r + 1)] = 1.0
    cracks = (cracks + np.roll(cracks, 1, 0) + np.roll(cracks, 1, 1)) / 3
    out = out * (1 - 0.27 * cracks[..., None]) + 0.02 * cracks[..., None]
    return np.clip(out * tone, 0, 1)


def meadow(tile: np.ndarray, sparse: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    N = 2048  # 16 m at 7.8 mm per texel, same density as the 4 m baked tile
    sparse_t = resize(sparse, 512, 512)  # Poly Haven grass ~2 m -> 4 m at this density
    # dry, straw-coloured patches rather than bare red earth
    lum = sparse_t.mean(axis=2, keepdims=True)
    straw = lum * np.array((1.05, 1.0, 0.68), np.float32) * (tile.mean() / lum.mean())
    sparse_t = 0.45 * sparse_t * (tile.mean() / sparse_t.mean()) + 0.55 * straw
    mask = periodic_noise(N, N, rng, (2, 3, 5))

    def choose(y: int, x: int) -> int:
        return 1 if mask[y, x] > 0.75 else 0

    out = bomb([tile, sparse_t], N, N, 256, rng, choose)
    hue = periodic_noise(N, N, rng, (1, 2, 4))[..., None]
    light = periodic_noise(N, N, rng, (2, 6, 13))[..., None]
    out = out * (1 + 0.10 * light)
    out = out * (1 + hue * np.array((0.06, 0.02, -0.05), np.float32))  # yellow-green vs blue-green
    return np.clip(out, 0, 1)


def verge(gravel: np.ndarray, meadow_tile: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """u = 0 at the asphalt edge, 1 at the meadow; 0.6 m across, 8 m along.

    128 x 1024 px: 213 px/m across, 128 px/m along. Sources are resized anisotropically
    so that gravel and grass keep their real proportions on the strip.
    """
    H, W = 1024, 128
    across = W / 0.6
    g = bomb([resize(gravel, 256, int(2.0 * across))], H, W, 96, rng)  # gravel texture ~2 m
    s = bomb([resize(meadow_tile, 512, int(4.0 * across))], H, W, 96, rng)  # meadow tile is 4 m
    g = g * 0.85 + g.mean(axis=2, keepdims=True) * 0.15
    u = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    noise = periodic_noise(H, W, rng, (3, 7, 15, 31))
    t = np.clip((u - 0.22 + 0.22 * noise) / 0.4, 0, 1)[..., None]
    out = g * (1 - t) + s * t
    # dark asphalt crumbs and dust right at the edge
    out[:, :6] = out[:, :6] * 0.8 + 0.06
    return np.clip(out, 0, 1)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--textures", required=True)
    parser.add_argument("--meadow", default="assets/vegetation/meadow_tile.png")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(script_args())
    src, out = Path(args.textures).resolve(), Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(20261204)
    fine, coarse, damaged = (load(src / f"{n}.png") for n in ("asphalt_04", "worn_asphalt", "road_damaged"))
    save(road([grey(fine, 0.25, 0.46), grey(coarse, 0.12, 0.44)], 7.5, rng, tone=1.0, wear=0.8),
         out / "road_provincial.png")
    save(road([grey(damaged, 0.14, 0.36), grey(coarse, 0.15, 0.34), grey(fine, 0.25, 0.37)], 4.6, rng,
              tone=1.0, wear=1.0), out / "road_village.png")
    # the top-down meadow bake is darker than lit ground in game
    tile = np.clip(load(Path(args.meadow).resolve()) * np.array((1.45, 1.45, 1.35), np.float32), 0, 1)
    save(meadow(tile, load(src / "sparse_grass.png"), rng), out / "meadow_large.png")
    save(verge(load(src / "gravel_ground_01.png"), tile, rng), out / "verge_strip.png")
    # Street View: pale grey-beige Lessini limestone, not the source's brown sandstone
    stone = grey(resize(load(src / "stacked_stone_wall.png"), 1024, 1024), 0.12, 0.56)
    save(stone * np.array((1.03, 1.0, 0.92), np.float32), out / "drystone_wall.png")
    paint = np.full((512, 64, 3), 0.86, np.float32) * np.array((1.0, 1.0, 0.97), np.float32)
    paint *= 1 - 0.25 * np.clip(periodic_noise(512, 64, rng, (3, 11, 23))[..., None], 0, 1)
    save(paint, out / "road_paint.png")
    print("SURFACES COMPLETE", flush=True)


if __name__ == "__main__":
    main()
