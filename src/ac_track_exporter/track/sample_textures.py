"""Original small textures for the refined sample section (no photographic sources).

Every generator returns ``(width, height, pixels)`` with pixels row-major, top row
first, as RGBA tuples. Cutouts use alpha 0/255 only (alpha-tested materials) and
fill transparent texels with the mean foliage colour so mipmaps do not darken edges.
Sizes stay small on purpose: these surfaces sit outside the racing line.
"""

from __future__ import annotations

import math
import random

RGBA = tuple[int, int, int, int]
Image = tuple[int, int, list[RGBA]]


def _clamp(v: float) -> int:
    return max(0, min(255, round(v)))


def _disc(px: list[RGBA], w: int, h: int, x0: float, y0: float, r: float, color: RGBA,
          wrap: bool = False) -> None:
    for y in range(max(0, int(y0 - r)), min(h, int(y0 + r) + 1)):
        dy = y - y0
        span = r * r - dy * dy
        if span < 0:
            continue
        half = math.sqrt(span)
        for x in range(int(x0 - half), int(x0 + half) + 1):
            if wrap:
                px[y * w + x % w] = color
            elif 0 <= x < w:
                px[y * w + x] = color


def _foliage(px: list[RGBA], w: int, h: int, rng: random.Random, x0: float, y0: float,
             radius: float, base: tuple[int, int, int], top: float, bottom: float,
             leaves: int, wrap: bool = False) -> None:
    """Cluster of leaf dabs, lit from above: lighter near ``top``, darker near ``bottom``."""
    for _ in range(leaves):
        a = rng.uniform(0, math.tau)
        d = radius * math.sqrt(rng.random())
        x, y = x0 + math.cos(a) * d, y0 + math.sin(a) * d * 0.85
        light = 1.12 - 0.42 * min(1.0, max(0.0, (y - top) / max(1.0, bottom - top)))
        light += 0.10 * (x0 - x) / max(radius, 1) * 0.5
        light *= rng.uniform(0.82, 1.12)
        color = (_clamp(base[0] * light), _clamp(base[1] * light), _clamp(base[2] * light), 255)
        _disc(px, w, h, x, y, rng.uniform(1.6, 3.6), color, wrap)


def _fill_transparent(px: list[RGBA]) -> list[RGBA]:
    solid = [p for p in px if p[3]]
    if not solid:
        return px
    n = len(solid)
    mean = (sum(p[0] for p in solid) // n, sum(p[1] for p in solid) // n, sum(p[2] for p in solid) // n, 0)
    return [p if p[3] else mean for p in px]


def _line(px: list[RGBA], w: int, h: int, a: tuple[float, float], b: tuple[float, float],
          r0: float, r1: float, color: RGBA) -> None:
    steps = max(1, int(math.dist(a, b)))
    for i in range(steps + 1):
        t = i / steps
        _disc(px, w, h, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, r0 + (r1 - r0) * t, color)


def broadleaf_tree(seed: int = 0) -> Image:
    """Deciduous tree (lime/robinia-like): trunk, a few limbs, open lobed crown."""
    w, h = 256, 320
    rng = random.Random(4100 + seed)
    px: list[RGBA] = [(0, 0, 0, 0)] * (w * h)
    bark = (88, 76, 60, 255)
    _line(px, w, h, (128, h - 1), (126, 170), 7, 4.5, bark)
    for _ in range(5):
        end = (128 + rng.uniform(-70, 70), rng.uniform(70, 150))
        _line(px, w, h, (127, rng.uniform(165, 200)), end, 3.2, 1.2, bark)
    lobes = [(128 + rng.uniform(-82, 82), rng.uniform(45, 175), rng.uniform(26, 44)) for _ in range(16)]
    for x, y, r in sorted(lobes, key=lambda lobe: -lobe[1]):
        base = rng.choice(((90, 126, 54), (102, 136, 60), (78, 112, 46)))
        _foliage(px, w, h, rng, x, y, r, base, 20, 210, int(r * r * 0.42))
    return w, h, _fill_transparent(px)


def woodland_edge(seed: int = 0) -> Image:
    """Horizontally tileable band of mixed woodland and scrub with an irregular top."""
    w, h = 512, 256
    rng = random.Random(5200 + seed)
    px: list[RGBA] = [(0, 0, 0, 0)] * (w * h)
    # Smooth crest line: tall trees and lower scrub alternate along the band.
    phases = [rng.uniform(0, math.tau) for _ in range(3)]

    def crest(x: float) -> float:
        return 70 + 34 * math.sin(math.tau * x / w * 2 + phases[0]) \
            + 20 * math.sin(math.tau * x / w * 5 + phases[1]) + 10 * math.sin(math.tau * x / w * 11 + phases[2])

    for _ in range(14):  # thin trunks, mostly hidden by foliage
        x = rng.uniform(0, w)
        for y in range(int(crest(x) + 30), h):
            _disc(px, w, h, x + 3 * math.sin(y / 23), y, 1.4, (96, 86, 68, 255), wrap=True)
    palette = ((96, 134, 56), (110, 144, 62), (84, 120, 50), (122, 150, 70), (74, 106, 44))
    # Back-to-front: masses lower in the band are drawn later and overlap the crowns behind.
    masses: list[tuple[float, float, float, float]] = []
    for _ in range(150):
        x = rng.uniform(0, w)
        top = crest(x) + rng.uniform(-6, 14)
        masses.append((x, rng.uniform(top + 14, h - 8), rng.uniform(16, 34), top))
    for i in range(48):  # scrub layer closes the band down to the verge
        x = (i + rng.uniform(0, 0.8)) * w / 48
        masses.append((x, rng.uniform(h - 40, h - 14), rng.uniform(14, 24), h - 70))
    for mx, my, r, top in sorted(masses, key=lambda m: m[1]):
        _foliage(px, w, h, rng, mx, my, r, rng.choice(palette), top, h, int(r * r * 0.5), wrap=True)
    return w, h, _fill_transparent(px)


def tall_grass(seed: int = 0) -> Image:
    """Roadside tall grass blades on transparent background, tileable in four columns."""
    w, h = 256, 96
    rng = random.Random(6300 + seed)
    px: list[RGBA] = [(0, 0, 0, 0)] * (w * h)
    for _ in range(300):
        # Each 64 px column is a tuft: dense at the centre, short and sparse at the sides,
        # so the card never shows a straight top edge.
        column = rng.randrange(4) * 64
        x = column + 32 + rng.gauss(0, 11)
        centre = 1 - min(1.0, abs(x - column - 32) / 30)
        height = (h - 6) * (0.25 + 0.75 * centre) * rng.uniform(0.45, 1.0)
        lean = (x - column - 32) * 0.45 + rng.uniform(-6, 6)
        dry = rng.random() < 0.2
        base = (150, 144, 92) if dry else rng.choice(((92, 124, 54), (104, 132, 60), (80, 110, 48)))
        steps = max(2, int(height))
        for i in range(steps):
            t = i / steps
            bx = x + lean * t * t
            by = h - 1 - i
            shade = 0.80 + 0.34 * t
            c = (_clamp(base[0] * shade), _clamp(base[1] * shade), _clamp(base[2] * shade), 255)
            width = 1.1 * (1 - t) + 0.35
            for dx in range(int(bx - width), int(bx + width) + 1):
                px[by * w + dx % w] = c
    return w, h, _fill_transparent(px)


def dry_stone_wall(seed: int = 0) -> Image:
    """Tileable rubble-stone wall, courses of irregular limestone with dark joints."""
    w, h = 256, 128
    rng = random.Random(7400 + seed)
    cw, ch = 26, 16  # jittered Voronoi cells: irregular rubble stones, wider than tall
    gx, gy = w // cw + 1, h // ch + 1
    seeds = {(i, j): ((i + rng.uniform(0.15, 0.85)) * cw, (j + rng.uniform(0.2, 0.8)) * ch,
                      rng.uniform(0.80, 1.12), rng.choice(((166, 156, 134), (150, 144, 128), (176, 162, 136))))
             for i in range(gx) for j in range(gy)}
    px: list[RGBA] = []
    for y in range(h):
        for x in range(w):
            i, j = x // cw, y // ch
            near = []
            for di in (-1, 0, 1):
                for dj in (-1, 0, 1):
                    key = ((i + di) % gx, j + dj)
                    if key in seeds:
                        sx, sy, tone, color = seeds[key]
                        sx += (i + di - key[0]) * cw  # wrap horizontally
                        near.append((((x - sx) * 0.8) ** 2 + (y - sy) ** 2, tone, color))
            near.sort(key=lambda n: n[0])
            gap = math.sqrt(near[1][0]) - math.sqrt(near[0][0])
            if gap < 1.6:
                px.append((76, 70, 60, 255))
                continue
            _, tone, color = near[0]
            shade = tone * (0.84 if gap < 3.2 else 1.0) + rng.uniform(-0.05, 0.05)
            px.append((_clamp(color[0] * shade), _clamp(color[1] * shade), _clamp(color[2] * shade), 255))
    return w, h, px


def plaster(seed: int = 0) -> Image:
    """Off-white weathered plaster for low boundary walls."""
    w, h = 64, 64
    rng = random.Random(8500 + seed)
    px = []
    for y in range(h):
        stain = 10 * (y / h) ** 3
        for _ in range(w):
            g = rng.uniform(-6, 6) - stain
            px.append((_clamp(214 + g), _clamp(208 + g), _clamp(192 + g), 255))
    return w, h, px


def meadow(seed: int = 0) -> Image:
    """Green mown meadow for the ground next to the road in the sample section."""
    w, h = 256, 256
    rng = random.Random(9600 + seed)
    px = []
    for y in range(h):
        for x in range(w):
            broad = 0.05 * math.sin(math.tau * x / 128) * math.cos(math.tau * y / 256)
            g = rng.uniform(-0.09, 0.09) + broad
            px.append((_clamp(84 * (1 + g)), _clamp(112 * (1 + g * 0.8)), _clamp(50 * (1 + g)), 255))
    for _ in range(900):  # a few dry or flowering specks
        x, y = rng.randrange(w), rng.randrange(h)
        px[y * w + x] = rng.choice(((150, 146, 96, 255), (190, 186, 150, 255), (120, 136, 70, 255)))
    return w, h, px
