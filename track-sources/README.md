# Dati di ingresso

Questa cartella contiene i dati con cui `scripts/build_real_road.py` costruisce il
tracciato. Il progetto d'esempio [`projects/mizzole-castagne.json`](../projects/mizzole-castagne.json)
punta a `track-sources/mizzole-castagne/`, quindi la build funziona subito dopo il clone:

```powershell
blender --background --factory-startup --python-exit-code 2 --python scripts\build_real_road.py -- --project projects\mizzole-castagne.json
```

Provenienza, licenze e come procurarsi gli stessi dati per un'altra strada:
[docs/manuale/04-dati-e-fonti.md](../docs/manuale/04-dati-e-fonti.md). Attribuzioni:
[ATTRIBUZIONI.md](../ATTRIBUZIONI.md).

## `mizzole-castagne/`

| File | Contenuto | Licenza | Serve alla build |
|---|---|---|---|
| `route.json` | percorso: way e nodi OpenStreetMap con le coordinate | ODbL 1.0, © OpenStreetMap contributors | sì |
| `dtm/12_2K_30*.asc` | 5 tessere DTM LiDAR 5 m, ESRI ASCII, EPSG:7795 (Fuso 12) | IODL 2.0, Regione del Veneto | sì |
| `background-20m.asc` | terreno di sfondo: DTM 25 m riproiettato da EPSG:3003 e ricampionato a 20 m | IODL 2.0, Regione del Veneto (dati elaborati) | sì, se presente |
| `background-provenance.json` | come è stato ottenuto `background-20m.asc` | — | no |
| `regional-roads.geojson` | grafo stradale regionale, campo `c_largh` per le classi di larghezza | IODL 2.0, Regione del Veneto | sì |
| `context-features.json` | edifici, muri, vigneti, strade vicine da OpenStreetMap | ODbL 1.0, © OpenStreetMap contributors | sì |
| `lidar-coverage.geojson`, `lidar-metadata.xml` | copertura e scheda metadati del LiDAR | IODL 2.0, Regione del Veneto | no |
| `guardrails.json` | guardrail rilevati a vista | dati del progetto | sì (senza, la build salta **tutti** i guardrail) |
| `moduli-bordo-strada.blend` | profilo del guardrail a doppia onda, importato dalla build | progetto, GPL-3.0-or-later | sì, con `guardrails.json` |
| `materials/asphalt_02_diff_1k.png`, `ASPHALT-SOURCE.txt` | asfalto Poly Haven ridotto a 1024 px e sua provenienza | CC0 1.0 | riserva |

I file derivati da OpenStreetMap restano sotto ODbL 1.0, anche se il codice del
repository è GPL.

## Originali Poly Haven (non inclusi)

Le texture e gli impostori in `assets/` sono già pronti; gli originali Poly Haven (circa
410 MB, CC0) servono solo per rigenerarli con `scripts/prepare_surface_textures.py` e
`scripts/bake_vegetation_impostors.py`. Si scaricano da `https://polyhaven.com/a/<nome>`:

- texture (`textures/polyhaven/`): asphalt_04, worn_asphalt, road_damaged, sparse_grass,
  leafy_grass, gravel_ground_01, rustic_stone_wall, stacked_stone_wall;
- modelli in risoluzione 1k, formato `.blend` (`vegetation/polyhaven/<nome>/`):
  grass_medium_01, island_tree_02, island_tree_03, shrub_01, shrub_02, tree_small_02.
