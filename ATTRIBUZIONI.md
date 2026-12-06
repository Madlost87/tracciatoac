# Attribuzioni e licenze

Dati, texture e modelli usati per il tracciato **Mizzole – Castagnè via Bisano** e per i
file di `track-sources/`. Dettagli, provenienza e motivazioni:
[docs/manuale/04-dati-e-fonti.md](docs/manuale/04-dati-e-fonti.md).
Questo file descrive le licenze e come il progetto le applica; non è una consulenza legale.

| Elemento | Origine | Licenza | Testo di attribuzione |
|---|---|---|---|
| Asse stradale (`route.json`), edifici, muri, vigneti (`context-features.json`), linea centrale nel `.blend.zip` | OpenStreetMap, estratti via Overpass il 3/12/2026 | [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) | © OpenStreetMap contributors, dati disponibili sotto ODbL — https://www.openstreetmap.org/copyright |
| Quote della strada (`dtm/*.asc`, `lidar-coverage.geojson`) | Regione del Veneto, DTM LiDAR 5 m (`r_veneto:c0101071_Lidar5m`), Geoportale IDT-RV 2.0 | [IODL 2.0](https://www.dati.gov.it/content/italian-open-data-license-v20) | Regione del Veneto – L.R. n. 28/76 - Formazione della Carta Tecnica Regionale |
| Terreno di sfondo (`background-20m.asc`) | Regione del Veneto, DTM 25 m, **riproiettato** da EPSG:3003 a EPSG:7795 e **ricampionato** a 20 m dal progetto | IODL 2.0 | Regione del Veneto – L.R. n. 28/76 - Formazione della Carta Tecnica Regionale (dati elaborati) |
| Classi di larghezza (`regional-roads.geojson`) | Regione del Veneto, "Rete stradale derivata da DataBase strati prioritario in scala 1:10.000" (`r_veneto:c01070240012_ElementoStradale`) | IODL 2.0 | Regione del Veneto – L.R. n. 28/76 - Formazione della Carta Tecnica Regionale |
| Foto di asfalto, prato, ghiaia, muri; modelli di alberi, cespugli, erba (originali non inclusi; texture derivate in `assets/`) | [Poly Haven](https://polyhaven.com): asphalt_02, asphalt_04, worn_asphalt, road_damaged, sparse_grass, gravel_ground_01, stacked_stone_wall, tree_small_02, shrub_01, shrub_02, grass_medium_01, island_tree_02, island_tree_03 | [CC0 1.0](https://polyhaven.com/license) | non richiesta; citati per cortesia |
| Texture di recinzioni e arredo, vernice, texture procedurali, prato `grass-natural-*` (immagine generata), configurazione CSP, render del manuale | progetto | GPL-3.0-or-later, come il repository | — |
| Posizioni di guardrail, recinzioni, arredo, segnaletica (`assets/mizzole-*-streetview.json`, `guardrails.json`) | note del progetto da osservazione visiva su Google Street View | dati del progetto | nessuna immagine Google inclusa (vedi sotto) |
| Modulo del guardrail a doppia onda (`moduli-bordo-strada.blend`) | progetto | GPL-3.0-or-later, come il repository | — |
| Codice `ac_track_exporter`, script, test | progetto | [GPL-3.0-or-later](LICENSE) | — |
| Scritte e loghi dei cartelloni degli sponsor (`assets/sponsors/`) | Carrozzeria Autofficina Revisioni MD; Gruppo Sempre Se' Mizzole | **esclusi dalla licenza del progetto**: marchi dei titolari | vedi [assets/sponsors/README.md](assets/sponsors/README.md) |

## Il tracciato pubblicato

Il tracciato (`release/actx_mizzole_castagne.zip`) e il progetto Blender
(`release/blender/actx_mizzole_castagne.blend.zip`) mettono insieme le parti del progetto,
distribuite come il resto del repository sotto **GPL-3.0-or-later**, e i dati e le texture
di terzi della tabella, che restano sotto le loro licenze (ODbL 1.0, IODL 2.0, CC0 1.0) e
richiedono le attribuzioni qui sotto. Una copia di questo file è dentro lo zip del tracciato.

## Avvisi

- **OpenStreetMap.** Il tracciato contiene dati © OpenStreetMap contributors, disponibili
  sotto Open Database License 1.0 (https://www.openstreetmap.org/copyright). Il tracciato
  è un *Produced Work*; `route.json`, `context-features.json` e il file
  `mizzole_castagne.centerline.json` sono database derivati e restano sotto **ODbL 1.0**,
  non sotto la GPL. L'attribuzione è scritta anche nella descrizione di `ui/ui_track.json`.
- **Regione del Veneto.** Quote del terreno e classi di larghezza: Regione del Veneto –
  L.R. n. 28/76 - Formazione della Carta Tecnica Regionale. Dati sotto Italian Open Data
  License 2.0 (https://www.dati.gov.it/content/italian-open-data-license-v20). I file in
  `track-sources/` derivati da questi dati mantengono la IODL 2.0. Il progetto non è
  approvato dalla Regione del Veneto.
- **Poly Haven.** Asset CC0 1.0 (https://polyhaven.com/license); gli originali non sono nel
  repository, si scaricano da `https://polyhaven.com/a/<nome>`.
- **Google Street View.** Usato solo come riferimento visivo, consultato online, per
  decidere dove mettere recinzioni, cartelli, guardrail e segnaletica. Nessuna immagine,
  screenshot o dato Google è incluso nel repository o nel tracciato.
- **Marchi.** "Assetto Corsa" e "Kunos" sono marchi dei rispettivi titolari. Il progetto
  non è affiliato né approvato da Kunos Simulazioni o 505 Games.
- **Sponsor.** I loghi e le scritte in `assets/sponsors/` (Carrozzeria Autofficina
  Revisioni MD, Gruppo Sempre Se' Mizzole) sono marchi dei rispettivi titolari, usati come
  sponsor dell'evento rappresentato nel tracciato. Non sono coperti dalla GPL né da altre
  licenze del progetto: nessun diritto di riuso è concesso.
- **Codice.** GPL-3.0-or-later, testo completo in [LICENSE](LICENSE).
