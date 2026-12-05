# Vegetation impostors

Small transparent PNGs used as crossed cards (X cards) for every tree, shrub and verge
plant of the track, plus the tiling meadow texture of the ground.

| File | Content | Source model |
|---|---|---|
| `tree_broadleaf_0..2.png` (512²) | one broadleaf tree from three azimuths | `tree_small_02` |
| `bushes_atlas.png` (512², 2×2) | four dense shrub clusters | `shrub_01` |
| `verge_atlas.png` (512², top / bottom) | 2.5 m strip of tall May grass / four wild weeds | `grass_medium_01`, `shrub_02` |
| `meadow_tile.png` (512²) | top-down meadow, seamless, 4 m per repeat | `grass_medium_01` |
| `olive_0..2.png` (512²) | olive trees, silver grey-green foliage (0 and 2: one tree from two azimuths; 1: leaning) | `island_tree_02`, `island_tree_03` |

Source: Poly Haven models (https://polyhaven.com), licence **CC0 1.0** (public domain,
no attribution required; redistribution allowed). Downloaded 2026-12-04 into
`track-sources/vegetation/polyhaven/` (outside the repository).

Rebuild with Blender 4.5:

    blender --background --factory-startup --python-exit-code 2 \
        --python scripts/bake_vegetation_impostors.py -- \
        --source <track-sources>/vegetation/polyhaven --out assets/vegetation [--only meadow|olive]

Orthographic Cycles renders, alpha thresholded to 0/255 (alpha-tested in AC), leaf colour
bled into transparent texels so mipmaps have no dark halos, spring tint after Street View.
`_raw/` holds intermediate renders and is not used by the build.
