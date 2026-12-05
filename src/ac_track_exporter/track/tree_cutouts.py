"""Original low-cost tree silhouettes for crossed billboard meshes."""
import math
import random

from .images import encode_png_rgba


def tree_cutout(species: int) -> bytes:
    w,h=160,224
    rng=random.Random(921+species)
    pixels=[(51,67,34,0)]*(w*h)
    for y in range(25,h):
        center=80+round(2*math.sin(y/36+species))
        for x in range(center-3,center+4):
            pixels[y*w+x]=(93,76,56,255)
    for tier in range(12):
        y0=23+tier*11
        if species == 0:
            spread=8+tier*4.8
        else:
            spread=(65 if species==1 else 45)*math.sin(math.pi*(tier+.65)/13)**.65
        for _ in range(72):
            x0=80+rng.uniform(-spread,spread)
            y1=y0+rng.uniform(-8,8)+(abs(x0-80)*.14 if species==0 else 0)
            r=rng.uniform(2,8)
            shade=rng.randrange(-19,22)
            base=((45,65,41),(62,86,40),(67,82,48))[species]
            for y in range(max(0,int(y1-r)),min(h,int(y1+r+1))):
                for x in range(max(0,int(x0-r)),min(w,int(x0+r+1))):
                    if (x-x0)**2+(y-y1)**2 < r*r and rng.random()>.13:
                        pixels[y*w+x]=(base[0]+shade,base[1]+shade,base[2]+shade//2,255)
    return encode_png_rgba(w,h,pixels)
