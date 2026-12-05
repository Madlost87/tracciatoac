# Texture di superficie

## Asfalto, prato, banchina, muri (CC0)

Generati da `scripts/prepare_surface_textures.py` a partire da texture fotografiche
**CC0 1.0 di Poly Haven** (https://polyhaven.com/license), scaricate in
`../track-sources/textures/polyhaven/` (fuori dal repository, 2k diffuse):
`asphalt_04`, `worn_asphalt`, `road_damaged`, `sparse_grass`, `gravel_ground_01`,
`stacked_stone_wall`. Il prato parte anche da `assets/vegetation/meadow_tile.png`
(render di `grass_medium_01`, CC0).

| File | Pixel | Copertura | Uso |
|---|---|---|---|
| `road_provincial.png` | 1024×2048 | carreggiata × 16 m | SP35, Via della Torre; varianti rifatta e consumata |
| `road_village.png` | 1024×2048 | carreggiata × 16 m | borghi e Via Bisano |
| `meadow_large.png` | 2048×2048 | 16 × 16 m | terreno (varianti secca, alture, sfondo) |
| `verge_strip.png` | 128×1024 | 0,6 m × 8 m | banchina: ghiaia sul bordo, poi erba |
| `drystone_wall.png` | 1024×1024 | 2 × 2 m | muri a secco rilevati su Street View |
| `road_paint.png` | 64×512 | — | vernice consumata (riserva) |

Contro l'effetto "piastrelle": l'asfalto usa UV allineati alla strada (u da bordo a
bordo, v lungo l'ascissa, una ripetizione ogni 16 m) e una sintesi a toppe sfumate
dalle foto, con corsie consumate, bordi polverosi e crepe sigillate. Il prato è a
toppe su 16 m, con variazioni ampie di tinta, e ogni variante di prato ha scala e
rotazione proprie, così le ripetizioni delle zone vicine non si allineano.

Rigenerare (Blender 4.5):

    blender --background --factory-startup --python-exit-code 2 \
        --python scripts/prepare_surface_textures.py -- \
        --textures ../track-sources/textures/polyhaven --out assets/surfaces

## Materiale originale precedente

`grass-natural-source-v1.png`: immagine originale generata con lo strumento integrato
di generazione immagini il 4 dicembre 2026. Non è una fotografia del luogo.
`grass-natural-v1.png`: versione 1024×1024 per il gioco; ridimensionata in Blender.
Nessuna immagine della reference OverTake o di Street View è inclusa.

Prompt usato:

Use case: photorealistic-natural. Asset type: original tileable diffuse albedo game texture for a lightweight realistic Italian hillclimb track. Create a square, orthographic directly overhead close photograph of natural roadside meadow ground in the Verona hills, covering approximately 4 by 4 metres: fine mixed dry olive green grass, scattered straw and small irregular patches of muted brown earth. Real photographic microtexture, subtle organic variation at multiple scales, subdued summer green ochre palette. Uniform flat diffuse illumination, no shadows, no perspective, no horizon, no objects, no rocks larger than 2cm, no text, no frame. Seamless tileable edges, fairly uniform average color to avoid conspicuous repeated blobs. This is a material scan, not an illustration or a landscape.
