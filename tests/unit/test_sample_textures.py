"""Original textures of the refined sample section: deterministic, small, well formed."""

import pytest

from ac_track_exporter.track import sample_textures as tex
from ac_track_exporter.track.images import encode_png_rgba

GENERATORS = [tex.broadleaf_tree, tex.woodland_edge, tex.tall_grass, tex.dry_stone_wall, tex.plaster, tex.meadow]
CUTOUTS = {tex.broadleaf_tree, tex.woodland_edge, tex.tall_grass}


@pytest.mark.parametrize("generator", GENERATORS, ids=lambda g: g.__name__)
def test_texture_is_deterministic_small_and_encodable(generator):
    w, h, pixels = generator()
    assert len(pixels) == w * h
    assert w <= 512 and h <= 512  # off-track surfaces stay light
    assert generator() == (w, h, pixels)
    assert encode_png_rgba(w, h, pixels).startswith(b"\x89PNG")


@pytest.mark.parametrize("generator", GENERATORS, ids=lambda g: g.__name__)
def test_alpha_is_binary_and_only_cutouts_are_transparent(generator):
    _, _, pixels = generator()
    alphas = {p[3] for p in pixels}
    assert alphas <= {0, 255}
    assert (0 in alphas) == (generator in CUTOUTS)


@pytest.mark.parametrize("generator", sorted(CUTOUTS, key=lambda g: g.__name__), ids=lambda g: g.__name__)
def test_transparent_texels_carry_foliage_colour(generator):
    _, _, pixels = generator()
    hidden = [p for p in pixels if p[3] == 0]
    assert hidden and all(p[:3] != (0, 0, 0) for p in hidden)  # no dark halo in mipmaps


def test_woodland_band_tiles_horizontally():
    w, h, pixels = tex.woodland_edge()
    left = [pixels[y * w][3] for y in range(h)]
    right = [pixels[y * w + w - 1][3] for y in range(h)]
    mismatched = sum(a != b for a, b in zip(left, right, strict=True))
    assert mismatched < h * 0.15
