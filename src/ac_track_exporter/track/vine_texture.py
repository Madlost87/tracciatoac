"""A tileable original grape trellis cutout across six metres of row."""
import math
import random

from .images import encode_png_rgba


def vine_texture() -> bytes:
    width, height = 768, 224
    rng = random.Random(389)
    pixels = [(60, 75, 38, 0)] * (width * height)

    def dab(x: int, y: int, radius: int, color: tuple[int, int, int, int]) -> None:
        for dy in range(-radius, radius+1):
            if 0 <= y+dy < height:
                span = round(radius * (1-abs(dy)/(radius+1)))
                for dx in range(-span, span+1):
                    pixels[(y+dy)*width+(x+dx)%width] = color

    for x in range(width):
        for y in (75, 130):
            pixels[y*width+x] = (96,92,76,255)
    for x in range(0,width,128):
        for y in range(36,height):
            dab(x+round(2*math.sin(y/38)),y,2,(96,75,48,255))
        for j in range(260):
            ox = rng.randrange(-65,65)
            y = int(90+15*math.cos(ox/18)+rng.gauss(0,22))
            light = rng.randrange(-20,25)
            dab(x+ox,y,rng.randrange(2,7),(70+light,88+light,39+light//2,255))
    for y in range(8,height):
        dab(12,y,3,(126,119,94,255))
    return encode_png_rgba(width,height,pixels)
