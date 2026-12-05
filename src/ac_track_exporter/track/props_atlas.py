"""Layout of ``assets/props/roadside_props.png`` (scripts/make_roadside_textures.py).

Regions are pixel rectangles (x0, y0, x1, y1) with a top-left origin in a 512 x 512
atlas; ``region_uv`` turns them into (u0, v0, u1, v1) with v0 at the bottom edge.
"""

from __future__ import annotations

ATLAS_PX = 512

REGIONS: dict[str, tuple[int, int, int, int]] = {
    "swatches": (0, 0, 256, 64),
    "warning_curve": (256, 0, 384, 128),
    "direction_blue": (384, 0, 512, 128),
    "place_castagne": (0, 64, 256, 128),
    "place_bisano": (0, 128, 256, 192),
    "place_mizzole_end": (0, 192, 256, 256),
    "mirror": (256, 128, 384, 256),
    "shrine_front": (384, 128, 512, 320),
    "wood_slats": (0, 256, 256, 320),
    "cabinet_front": (256, 256, 384, 384),
    "pole_bin": (384, 320, 512, 384),
    "dumpster_side": (0, 320, 256, 448),
    "pedestrian_sign": (256, 384, 384, 512),
    "glass_bell": (384, 384, 512, 512),
    "metal": (0, 448, 128, 512),
    "warning_generic": (128, 448, 192, 512),
}

# 8 x 2 grid of 32 px colour squares in "swatches", index = row * 8 + column
SWATCH = {name: i for i, name in enumerate((
    "bin_grey", "dark_grey", "glass_green", "brown", "yellow", "blue", "white", "galvanised",
    "wood", "concrete", "red", "black", "orange", "cabinet", "plaster", "terracotta",
))}
SWATCH_RGB = (
    (0.50, 0.52, 0.51), (0.24, 0.25, 0.25), (0.16, 0.41, 0.22), (0.37, 0.24, 0.15),
    (0.84, 0.70, 0.16), (0.16, 0.31, 0.59), (0.88, 0.88, 0.86), (0.59, 0.60, 0.59),
    (0.47, 0.35, 0.23), (0.67, 0.65, 0.61), (0.69, 0.16, 0.14), (0.10, 0.10, 0.10),
    (0.84, 0.43, 0.12), (0.75, 0.75, 0.71), (0.84, 0.78, 0.67), (0.59, 0.29, 0.20),
)


def region_uv(name: str, inset_px: float = 0.5) -> tuple[float, float, float, float]:
    x0, y0, x1, y1 = REGIONS[name]
    return ((x0 + inset_px) / ATLAS_PX, 1 - (y1 - inset_px) / ATLAS_PX,
            (x1 - inset_px) / ATLAS_PX, 1 - (y0 + inset_px) / ATLAS_PX)


def swatch_uv(name: str) -> tuple[float, float, float, float]:
    """A flat colour: the inner 16 px of the swatch, away from its neighbours in the mips."""
    i = SWATCH[name]
    x0, y0 = (i % 8) * 32 + 8, (i // 8) * 32 + 8
    return (x0 / ATLAS_PX, 1 - (y0 + 16) / ATLAS_PX, (x0 + 16) / ATLAS_PX, 1 - y0 / ATLAS_PX)
