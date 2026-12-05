"""Original repeatable 512px surface textures, with detail at several scales."""

from __future__ import annotations

import math
import random

from .images import encode_png_rgba


def surface_texture(
    kind: str, size: int = 512, tint: tuple[int, int, int] | None = None,
    shutters: tuple[int, int, int] = (52,65,58), window_width: float = .22,
) -> bytes:
    """Generate bounded, seamless albedo; no lighting or third-party assets baked in."""
    colors = {'road': (72, 73, 71), 'grass': (91, 100, 57), 'stone': (132, 127, 113),
              'roof': (138, 81, 57), 'facade': (186, 178, 157), 'bark': (88, 76, 58),
              'leaves': (63, 79, 43)}
    base = tint if tint is not None else colors[kind]
    rng = random.Random(4901 + sum(ord(c) for c in kind))
    grids = {n: [[rng.uniform(-1, 1) for _ in range(n)] for _ in range(n)] for n in (4,16,64)}

    def noise(x: int, y: int, n: int) -> float:
        u, v = x*n/size, y*n/size
        ix, iy = int(u), int(v)
        a, b = u-ix, v-iy
        a, b = a*a*(3-2*a), b*b*(3-2*b)
        g = grids[n]
        return (g[iy%n][ix%n]*(1-a)+g[iy%n][(ix+1)%n]*a)*(1-b) + (
            g[(iy+1)%n][ix%n]*(1-a)+g[(iy+1)%n][(ix+1)%n]*a)*b

    pixels = []
    for y in range(size):
        for x in range(size):
            broad, medium, fine = noise(x,y,4), noise(x,y,16), noise(x,y,64)
            grain = rng.uniform(-1,1)
            value = broad*9 + medium*7 + fine*5 + grain*6
            color = list(base)
            if kind == 'road':
                value = broad*5 + medium*3 + fine*3 + grain*11
                value -= max(0, broad + medium*.24 - .32)*16
                if rng.random() < .045:
                    value += 17  # exposed aggregate, rather than uniform grey
            elif kind in ('grass','leaves'):
                value = broad*17 + medium*13 + fine*8 + grain*9
                color[0] += int(medium*5)
                color[1] += int(broad*4)
            elif kind == 'stone':
                row = int(y/(size/8))
                dx = (x + (row%2)*size/12) % (size/6)
                dy = y % (size/8)
                if dx < 2 or dy < 2:
                    value -= 25
                value += 4*math.sin(row*8.7 + int((x+(row%2)*size/12)/(size/6))*3.1)
            elif kind == 'roof':
                dx, dy = x % (size/12), y % (size/8)
                value += 12*math.sin(dx/(size/12)*math.tau)
                if dy < 3:
                    value -= 23
            elif kind == 'facade':
                # One repeat spans 6m: two floors, two recessed shuttered windows.
                u, v = x/size, y/size
                wx, wy = (u*2)%1, (v*2)%1
                if abs(wx-.5) < window_width and .30 < wy < .76:
                    color = list(shutters)
                    value = grain*3
                    if .38 < wx < .62:
                        color = [49,57,59]
                    if abs(wx-.5)<.012 or abs(wy-.53)<.012:
                        color = [130,124,109]
                elif abs(wx-.5) < window_width+.025 and .28 < wy < .78:
                    value += 14
            elif kind == 'bark':
                value += 10*math.sin(x/size*math.tau*29 + medium*2)
            rgb = [max(0,min(255,round(c+value))) for c in color]
            pixels.append((rgb[0],rgb[1],rgb[2],255))
    return encode_png_rgba(size,size,pixels)
