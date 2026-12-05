# 4. Dati e fonti

[← Architettura](03-architettura.md) · [Indice](../../README.md#manuale) · [Costruire il tracciato →](05-costruire-il-tracciato.md)

Questo capitolo elenca **ogni dato di ingresso** del tracciato: cos'è, da dove viene, con
quale licenza, quale codice lo legge, se è nel repository pubblico e come procurarsi lo
stesso tipo di dato per un'altra strada. Il riepilogo delle attribuzioni è in
[ATTRIBUZIONI.md](../../ATTRIBUZIONI.md).

> **Nota.** Qui si descrivono i termini delle licenze e che cosa fa il progetto per
> rispettarli. **Non è una consulenza legale.** Le pagine delle licenze e dei portali sono
> state lette il 5 dicembre 2026 (elenco in [§4.10](#410-fonti-consultate)); i termini
> possono cambiare. **da verificare** segna ciò che non è stato possibile controllare,
> **dedotto** ciò che è ricostruito da indizi.

## 4.1 Quadro d'insieme

Tutti i dati di ingresso stanno in una cartella indicata da `source_dir` nel file di
progetto (`projects/mizzole-castagne.json` → `../track-sources/mizzole-castagne`). Gli
asset fotografici CC0 originali stanno in due cartelle sorelle, usate solo da script di
preparazione e non dalla build.

| File | Che cosa è | Origine | Licenza | Letto da | Nel repo pubblico |
|---|---|---|---|---|---|
| `route.json` | percorso: 237 nodi OSM in ordine, 15 way, coordinate | OpenStreetMap via Overpass | ODbL 1.0 | [build_real_road.py:75](../../scripts/build_real_road.py#L75) | sì |
| `dtm/12_2K_30xx.asc` (5) | quote del terreno, griglia 5 m | Regione del Veneto, DTM LiDAR 5 m | IODL 2.0 | [build_real_road.py:86](../../scripts/build_real_road.py#L86) | sì |
| `lidar-coverage.geojson` | quadro d'unione delle tessere LiDAR (9 poligoni) | Regione del Veneto, WFS `rv:c0101071_lidar5m` | IODL 2.0 | nessun codice (documentazione) | sì |
| `lidar-metadata.xml` | scheda metadati del quadro d'unione | Geoportale IDT-RV 2.0 | scheda pubblica | nessun codice (documentazione) | sì |
| `background-20m.asc` | terreno di sfondo, 20 m | Regione del Veneto, DTM 25 m, riproiettato | IODL 2.0 (da verificare sulla scheda del dataset) | [build_real_road.py:87-88](../../scripts/build_real_road.py#L87) | sì |
| `background-provenance.json` | nota di provenienza dello sfondo | progetto | (nota del progetto) | nessun codice | sì |
| `regional-roads.geojson` | 102 elementi stradali con classe di larghezza `c_largh` | Regione del Veneto, WFS `rv:c01070240012_elementostradale` | IODL 2.0 | [build_real_road.py:120-128](../../scripts/build_real_road.py#L120) — **obbligatorio** | sì |
| `context-features.json` | 1.487 elementi OSM: edifici, muri, recinzioni, uso del suolo | OpenStreetMap via Overpass | ODbL 1.0 | [build_real_road.py:251-256](../../scripts/build_real_road.py#L251) | sì |
| `guardrails.json` | un tratto di guardrail (1.468–1.526 m) | rilievo visivo del progetto su Street View | dato del progetto | [roadside_adapter.py:18](../../src/ac_track_exporter/addon/roadside_adapter.py#L18) | sì (vedi §4.5) |
| `moduli-bordo-strada.blend` | 4 profili: 2 guardrail, 2 staccionate | modellato per il progetto (dedotto) | da verificare | [roadside_adapter.py:45](../../src/ac_track_exporter/addon/roadside_adapter.py#L45) | **non così com'è** (vedi §4.7) |
| `materials/ASPHALT-SOURCE.txt` | nota di provenienza | progetto | — | nessun codice | sì |
| `materials/asphalt_02_diff_1k.png` | asfalto 1024 px, ripiego | Poly Haven `asphalt_02`, ridotto | CC0 1.0 | [build_real_road.py:286](../../scripts/build_real_road.py#L286), solo se manca `road_provincial.png` | sì (facoltativo) |
| `materials/asphalt_02_diff_4k.jpg` | originale 4k | Poly Haven `asphalt_02` | CC0 1.0 | nessun codice | no, link |
| `../textures/polyhaven/*.png` (8) | foto 2k di asfalto, prato, ghiaia, muri | Poly Haven | CC0 1.0 | [prepare_surface_textures.py](../../scripts/prepare_surface_textures.py) | no, link |
| `../vegetation/polyhaven/*` (6 modelli) | modelli 3D di alberi, cespugli, erba | Poly Haven | CC0 1.0 | [bake_vegetation_impostors.py](../../scripts/bake_vegetation_impostors.py) | no, link |

Dimensioni: `track-sources/mizzole-castagne/` circa 19,6 MB in tutto (di cui 11,1 MB il
JPG 4k); `textures/polyhaven/` 164 MB; `vegetation/polyhaven/` 248 MB.

## 4.2 I dati della strada, file per file

### `route.json` — il percorso (OpenStreetMap)

- **Contenuto**: `node_ids` (237 id di nodi OSM, dal nodo 304673961 a Mizzole al nodo
  1437468834 in Piazza Guglielmo Marconi a Castagnè), `coordinates` (237 coppie
  **[longitudine, latitudine]** WGS84), `way_ids` (15 way), `length_m` = 7.371,8 m,
  `attribution` ("© OpenStreetMap contributors · ODbL 1.0"), `source_timestamp`
  `2026-12-03T15:33:20Z`. 23,9 kB.
- **Cosa legge la build**: solo `node_ids`, `coordinates` e `way_ids`
  ([build_real_road.py:75-81](../../scripts/build_real_road.py#L75)). I campi `name`,
  `status`, `via_node`, `segments` e `landmarks` sono note di una fase precedente di scelta
  del percorso (citano una variante per Trezzolano: il `via_node` non è tra i nodi del
  percorso e la somma di `segments` non corrisponde a `length_m`); la build li ignora.
- **Come è stato ottenuto**: dati OSM scaricati il 3 dicembre 2026 da un'istanza Overpass
  (dedotto da `source_timestamp`, che ha la forma del `timestamp_osm_base` di Overpass). Lo
  script che ha prodotto questo formato **non è nel repository** (da verificare). Il comando
  del progetto `ac-track-exporter osm-fetch` ([osm.py](../../src/ac_track_exporter/geo/osm.py),
  [osm-import.md](../osm-import.md)) scarica le way per id ma produce un file `.osm.json`,
  non `route.json`.
- **Licenza**: ODbL 1.0, © OpenStreetMap contributors. È una **estrazione** dal database
  OSM, quindi un *Derivative Database*: pubblicato, resta sotto ODbL (vedi §4.6).

### `dtm/12_2K_3007.asc`, `3008`, `3087`, `3088`, `3089` — quote LiDAR 5 m

- **Contenuto**: 5 griglie ESRI ASCII di 400 × 400 celle da 5 m (2 × 2 km ciascuna),
  origine al centro della cella (`xllcenter`/`yllcenter`), NoData −9999. Coordinate nel
  sistema regionale **RDN2008 / Fuso 12** (meridiano 12° E, k = 1, falso est 3.000.000 m;
  la scheda metadati indica EPSG:6876 "RDN2008-12NE"; la build usa l'ordine est-nord,
  EPSG:7795). Da 0,96 a 1,16 MB l'una, 4,8 MB in tutto.
- **Origine**: Regione del Veneto, prodotto **DTM LIDAR 5M** (campo `tipologia` del quadro
  d'unione). Il nome di ogni tessera corrisponde al campo `nome` di
  `lidar-coverage.geojson`. Da quale pagina del Geoportale siano state scaricate le tessere
  **non è registrato** (da verificare): il quadro d'unione si consulta sul WebGIS
  `https://idt2.regione.veneto.it/idt/webgis/viewer?previewLayerId=14110`.
- **Licenza**: IODL 2.0. Il campo `useLimitation` della scheda in `lidar-metadata.xml`
  dice `IODL 2.0`, con il link `http://publications.europa.eu/resource/authority/licence/IODL_2_0`,
  e nessun vincolo di accesso pubblico. Quella scheda descrive il quadro d'unione; per le
  tessere vale anche la regola generale del Geoportale (dati IDT-RV sotto IODL 2.0).
- **Uso**: campionamento delle quote della linea centrale (levigate con σ = 5 m; le buche sono corrette solo localmente, vedi [03-architettura.md](03-architettura.md)) e del
  terreno vicino alla strada ([build_real_road.py:86-109](../../scripts/build_real_road.py#L86),
  [dtm.py](../../src/ac_track_exporter/geo/dtm.py), ADR
  [0013](../decisions/0013-offline-terrain-prototype.md)).

### `lidar-coverage.geojson` e `lidar-metadata.xml` — documentazione del LiDAR

- `lidar-coverage.geojson` (47 kB): 9 poligoni del layer WFS `rv:c0101071_lidar5m`
  ("Quadro Unione DTM 5 metri da voli Lidar") con `nome`, `fuso` ("Fuso 12") e
  `tipologia` ("DTM LIDAR 5M"), in EPSG:4326. Formato tipico dell'uscita GeoJSON di
  GeoServer (`totalFeatures`, `crs`). Serve a capire quali tessere scaricare.
- `lidar-metadata.xml` (32 kB): scheda ISO 19139 `r_veneto:c0101071_Lidar5m`, data
  2024-06-25, scaricabile da
  `https://idt2.regione.veneto.it/geoportal/rest/document?id=r_veneto%3Ac0101071_Lidar5m`.
  Contiene solo contatti istituzionali dell'ufficio regionale.
- Nessun codice li legge: documentano provenienza e licenza.

### `background-20m.asc` e `background-provenance.json` — terreno di sfondo

- **Contenuto**: griglia ESRI ASCII 304 × 220 celle da 20 m (6,1 × 4,4 km), origine
  all'angolo (`xllcorner` 2925260, `yllcorner` 5037180), già in EPSG:7795. 530 kB.
- **Origine** (da `background-provenance.json`): "Regione del Veneto DTM25", sistema di
  partenza **EPSG:3003** (Monte Mario / Italy zone 1), cella 25 m, **riproiettato** in
  EPSG:7795 e ricampionato a 20 m con **pyproj**. L'operazione registrata è "Inverse of
  Italy zone 12 + RDN2008 to ETRS89 (1) + Inverse of Monte Mario to ETRS89 (1) + Italy
  zone 1", cioè la catena EPSG:7795 → EPSG:3003: coerente con un ricampionamento che, per
  ogni cella di destinazione, cerca il punto nella griglia d'origine (dedotto). Lo script di
  preparazione **non è nel repository** (da verificare); la build e l'add-on non dipendono
  da pyproj ([ADR 0013](../decisions/0013-offline-terrain-prototype.md)).
- **Uso**: solo sfondo, dove il LiDAR non copre; le quote della strada restano LiDAR
  ([build_real_road.py:87-100](../../scripts/build_real_road.py#L87)). Il ricampionamento a
  20 m non aggiunge dettaglio. Il file è facoltativo: senza, il terreno si ferma a 120 m
  dalla strada.
- **Licenza**: la Regione pubblica il DTM 25 m come dato aperto e le sue pagine
  indicano IODL 2.0 per i dati cartografici; la **scheda metadati specifica del DTM 25 m
  non è stata trovata** nel catalogo IDT-RV 2.0 (da verificare). Il file è una
  **elaborazione** (riproiezione + ricampionamento), permessa da IODL 2.0.

### `regional-roads.geojson` — larghezze dalla viabilità regionale

- **Contenuto**: 102 elementi stradali (`LineString`/`MultiLineString`, EPSG:4326) con
  22 attributi del layer regionale, fra cui `nome`, `percorsoam` (es. "SP 37B DI CASTAGNE'
  (VR)"), `clas_amm` e **`c_largh`** (classe di larghezza: qui 1, 2 o 3). 127 kB.
- **Origine**: dataset regionale **"Rete stradale derivata da DataBase strati prioritario
  in scala 1:10.000"** ("Grafo stradale della Regione Veneto"), identificativo
  `r_veneto:c01070240012_ElementoStradale`, layer WFS `rv:c01070240012_elementostradale`
  su `idt2-geoserver.regione.veneto.it` (nativo in EPSG:3003). Gli attributi del file
  coincidono uno per uno con lo schema del layer (`DescribeFeatureType`), e il formato è
  l'uscita GeoJSON di GeoServer: quindi è un estratto WFS in EPSG:4326 (dedotto); il
  riquadro usato per l'estrazione non è registrato (da verificare). Secondo la scheda, la
  revisione è del 2011 e gli archi sono estratti dalla Carta Tecnica Regionale.
- **Licenza**: la scheda metadati del dataset riporta `useLimitation` "IODL 2.0" e il link
  europeo alla licenza IODL 2.0, senza limiti all'accesso pubblico.
- **Uso**: **obbligatorio**. Per ogni campione della linea centrale si prende l'elemento
  regionale più vicino entro 15 m e si converte la classe in larghezza (1 → 3,2 m,
  2 → 4,5 m, 3 → 6,5 m, 4 → 8,5 m, altrimenti 4,5 m), poi si leviga e si moltiplica per 1,5;
  fra 3.100 e 4.890 m la larghezza è fissata a 2,8 m da stima visiva
  ([build_real_road.py:120-147](../../scripts/build_real_road.py#L120)). Sono **stime**, non
  misure. Il significato ufficiale dei codici `c_largh` non è stato verificato sulla
  specifica regionale (da verificare).

### `context-features.json` — edifici, muri, vigneti (OpenStreetMap)

- **Contenuto**: lista di 1.487 oggetti `{id, tags, coordinates}` (coordinate
  [lon, lat]): 1.048 con `building`, 241 con `barrier`, 200 con `landuse`. Riquadro dei
  dati: lon 11,0452–11,1157, lat 45,4678–45,5144. 587 kB.
- **Origine**: OpenStreetMap, estratto per riquadro con Overpass (dedotto dal contenuto;
  query e script non conservati, da verificare). Molti edifici portano il tag
  `source=Regione_del_Veneto_LR28_…`: sono stati importati in OSM dalla Carta Tecnica
  Regionale, con autorizzazione citata nel tag; nel database OSM sono sotto ODbL.
- **Uso**: volumi indicativi di edifici, muri (`barrier=wall|retaining_wall|fence|hedge`) e
  vigneti (`landuse=vineyard`) in
  [context_adapter.py](../../src/ac_track_exporter/addon/context_adapter.py); facoltativo.
- **Licenza**: ODbL 1.0, *Derivative Database* come `route.json`.

### `guardrails.json` e `moduli-bordo-strada.blend` — guardrail

- `guardrails.json` (241 byte): un solo tratto, 1.468–1.526 m a sinistra, profilo
  "Guardrail singolo a doppia onda", con la nota della posizione da cui è stato guardato su
  Street View. È un **dato del progetto** (osservazione annotata a mano). Gli altri tratti
  sono in [assets/mizzole-guardrails-streetview.json](../../assets/mizzole-guardrails-streetview.json)
  e vengono aggiunti dallo stesso codice ([roadside_adapter.py:17-26](../../src/ac_track_exporter/addon/roadside_adapter.py#L17));
  formato in [11-file-di-rilievo.md](11-file-di-rilievo.md).
- `moduli-bordo-strada.blend` (407 kB, Blender 4.5): libreria con 4 oggetti — "Guardrail
  singolo a doppia onda", "Guardrail doppio a onde", "Staccionata a due traverse",
  "Staccionata a stecche verticali" — e 2 materiali ("Acciaio zincato", "Legno
  stagionato"). Nessuna immagine incorporata. Chi l'abbia modellato non è documentato nel
  repository (dedotto: modellato per il progetto; da verificare).
- **Attenzione**: se `guardrails.json` esiste, la build **richiede** la libreria
  ([roadside_adapter.py:45-47](../../src/ac_track_exporter/addon/roadside_adapter.py#L45));
  se `guardrails.json` manca, `place_guardrails()` esce subito e salta **anche** i tratti di
  `assets/mizzole-guardrails-streetview.json`.

### `materials/` — asfalto di ripiego

- `asphalt_02_diff_4k.jpg` (11,1 MB): diffuse 4k originale di **Asphalt 02** (Rob Tuytel /
  Poly Haven, CC0), https://polyhaven.com/a/asphalt_02. Nessun codice lo legge.
- `asphalt_02_diff_1k.png` (2,1 MB): lo stesso ridotto a 1024 px e convertito in PNG con
  Blender (`ASPHALT-SOURCE.txt`). Usato **solo** se manca
  `assets/surfaces/road_provincial.png`, con ripetizione ogni 3 m
  ([build_real_road.py:286-306](../../scripts/build_real_road.py#L286)). Nella build attuale
  quel file c'è, quindi il PNG non entra nel KN5.

## 4.3 Texture e modelli CC0 di Poly Haven

Scaricati il 4 dicembre 2026 (texture: diffuse 2k; modelli: versione 1k `.blend` con
texture) da https://polyhaven.com, licenza **CC0 1.0**: nessuna attribuzione richiesta,
uso commerciale e ridistribuzione permessi (https://polyhaven.com/license). Il progetto li
cita comunque. I link sotto sono costruiti dai nomi dei file; `asphalt_02`,
`road_damaged`, `worn_asphalt` e `island_tree_03` sono stati controllati sull'API di
Poly Haven.

| Asset | Tipo | Usato per | Script |
|---|---|---|---|
| [asphalt_04](https://polyhaven.com/a/asphalt_04), [worn_asphalt](https://polyhaven.com/a/worn_asphalt), [road_damaged](https://polyhaven.com/a/road_damaged) | texture | `road_provincial.png`, `road_village.png` | [prepare_surface_textures.py:226-230](../../scripts/prepare_surface_textures.py#L226) |
| [sparse_grass](https://polyhaven.com/a/sparse_grass) | texture | `meadow_large.png` | idem, riga 233 |
| [gravel_ground_01](https://polyhaven.com/a/gravel_ground_01) | texture | `verge_strip.png` | idem, riga 234 |
| [stacked_stone_wall](https://polyhaven.com/a/stacked_stone_wall) | texture | `drystone_wall.png` | idem, riga 236 |
| [rustic_stone_wall](https://polyhaven.com/a/rustic_stone_wall), [leafy_grass](https://polyhaven.com/a/leafy_grass) | texture | scaricate ma **non usate** dallo script attuale | — |
| [asphalt_02](https://polyhaven.com/a/asphalt_02) | texture | ripiego dell'asfalto (vedi sopra) | `build_real_road.py` |
| [tree_small_02](https://polyhaven.com/a/tree_small_02) | modello | `tree_broadleaf_0..2.png` | [bake_vegetation_impostors.py](../../scripts/bake_vegetation_impostors.py) |
| [shrub_01](https://polyhaven.com/a/shrub_01) | modello | `bushes_atlas.png` | idem |
| [shrub_02](https://polyhaven.com/a/shrub_02), [grass_medium_01](https://polyhaven.com/a/grass_medium_01) | modelli | `verge_atlas.png`, `meadow_tile.png` | idem |
| [island_tree_02](https://polyhaven.com/a/island_tree_02), [island_tree_03](https://polyhaven.com/a/island_tree_03) | modelli | `olive_0..2.png` | idem |

Per rigenerare: [assets/surfaces/README.md](../../assets/surfaces/README.md) e
[assets/vegetation/README.md](../../assets/vegetation/README.md); dettagli in
[07-scenografia.md](07-scenografia.md).

## 4.4 Risorse del repository (`assets/`)

| Percorso | Origine | Stato |
|---|---|---|
| `assets/surfaces/road_*.png`, `meadow_large.png`, `verge_strip.png`, `drystone_wall.png` | sintetizzati da foto CC0 Poly Haven (§4.3) | derivati CC0, nel repo |
| `assets/surfaces/road_paint.png` | generato dallo script (vernice consumata) | originale, nel repo |
| `assets/surfaces/grass-natural-source-v1.png`, `grass-natural-v1.png` | immagine **generata** con uno strumento di generazione di immagini il 4/12/2026, prompt nel [README](../../assets/surfaces/README.md); non è una foto del luogo | originale, nel repo |
| `assets/vegetation/*.png` | render ortografici dei modelli Poly Haven (impostor) | derivati CC0, nel repo |
| `assets/vegetation/_raw/` | render intermedi, non usati dalla build | nel repo |
| `assets/props/*.png` | generati con numpy da [make_roadside_textures.py](../../scripts/make_roadside_textures.py), nessuna foto ([README](../../assets/props/README.md)) | originali, nel repo |
| `assets/mizzole-*-streetview.json` (4) | posizioni annotate dal rilievo visivo (§4.5) | dati del progetto, nel repo |
| `assets/mizzole-csp.ini` | configurazione CSP scritta per il progetto | originale, nel repo |
| texture procedurali (`road`, `grass`, `stone`, `roof`, `facade`, `bark`, `leaves`, colori pieni) | generate dal codice durante la build ([surface_textures.py](../../src/ac_track_exporter/track/surface_textures.py)) | non sono file |
| `docs/manuale/img/*.jpg` | render del tracciato costruito | originali, nel repo |

Il repository è sotto **GPL-3.0-or-later** ([ADR 0004](../decisions/0004-project-license.md));
le opere CC0 possono essere incorporate senza vincoli. I dati in `track-sources/` invece
**conservano la licenza della fonte** (ODbL o IODL 2.0), indicata in
[ATTRIBUZIONI.md](../../ATTRIBUZIONI.md).

## 4.5 Street View: solo riferimento visivo

**Metodo.** Il 4 e il 5 dicembre 2026 il percorso è stato guardato su Google Street View
(immagini per lo più di aprile 2026, alcune di altre date), circa ogni 50 m, nel senso di
marcia. Per ogni tratto si è annotato **a parole e in metri dalla partenza** che cosa c'è
ai lati: tipo di recinzione, guardrail, cartelli, segnaletica orizzontale, tipo di asfalto,
muri, vegetazione. Le note sono in
[street-view-full-route.md](../references/street-view-full-route.md) e
[sample-section-0-500.md](../references/sample-section-0-500.md); le posizioni usate dalla
build sono nei file `assets/mizzole-*-streetview.json` e in `guardrails.json`
(formato: [11-file-di-rilievo.md](11-file-di-rilievo.md)). Le stazioni sono stime a
occhio rispetto alla linea centrale ricavata da OSM, non misure prese dalle immagini.

**Cosa non si è fatto.** Nessuna immagine Street View, screenshot o ritaglio è nel
repository o nel tracciato; nessuna texture è ricavata da foto Google; nessuna geometria è
stata ricalcata dalle immagini; nessun dato è stato scaricato in blocco. Planimetria e
quote vengono da OSM e dalla Regione del Veneto; le texture sono CC0 o originali.

**Che cosa dicono i termini Google (sintesi neutra).**

- I *Termini di servizio aggiuntivi di Google Maps/Google Earth*, sezione 2, vietano fra
  l'altro di copiare i contenuti (salvo permessi o eccezioni di legge), di scaricarli in
  blocco, di ridistribuirli e di usarli per creare o arricchire un altro dataset
  cartografico destinato a un servizio sostitutivo (https://www.google.com/help/terms_maps/).
- Le *Geo Guidelines* di Google per Street View escludono screenshot e uso in stampa, e
  vietano in ogni caso di digitalizzare o ricalcare dati dalle immagini, di scaricarle
  per l'uso offline e di unirle
  (https://about.google/brand-resource-center/products-and-services/geo-guidelines/).
- Le stesse pagine non trattano in modo esplicito l'uso delle immagini come **riferimento
  visivo** consultato dal vivo, che è ciò che fa questo progetto.

Le annotazioni del progetto sono osservazioni scritte a mano, ma descrivono oggetti visti
nelle immagini: se questo rientri o meno nel divieto di "creare dati dalle immagini" è una
valutazione che spetta a chi pubblica (da verificare). Per un'altra strada, l'alternativa
che evita la questione è un sopralluogo con foto proprie, oppure immagini a licenza aperta
come Mapillary (licenza CC BY-SA, da verificare) o ortofoto con licenza che ne permetta
l'uso.

## 4.6 Le licenze in breve

### OpenStreetMap — ODbL 1.0

- Attribuzione: "© OpenStreetMap contributors", con l'indicazione che i dati sono sotto
  ODbL e il link https://www.openstreetmap.org/copyright. Le linee guida dell'OSMF per
  videogiochi e simulazioni ammettono l'attribuzione nella schermata iniziale, nei crediti
  o nel menu, purché le informazioni di licenza siano facili da trovare.
- **Produced Work** (ODbL §4.3): il tracciato (KN5 e cartella) è un'opera prodotta dai
  dati. Chi lo usa pubblicamente deve avvisare che contiene dati OSM disponibili sotto ODbL.
  Il progetto scrive l'attribuzione nella `description` di `ui_track.json`
  ([build_real_road.py:110-116](../../scripts/build_real_road.py#L110),
  [road_builder.py:201-205](../../src/ac_track_exporter/geo/road_builder.py#L201)); va
  ripetuta nella pagina di pubblicazione.
- **Derivative Database** (ODbL §4.4): `route.json`, `context-features.json` e il file
  `mizzole_castagne.centerline.json` incluso in `release/blender/actx_mizzole_castagne.blend.zip`
  sono database derivati; se pubblicati devono restare sotto ODbL, con il testo o l'URI
  della licenza accanto (§4.2).
- **Accesso al database derivato** (ODbL §4.6): chi usa pubblicamente un Produced Work
  ricavato da un database derivato deve offrire il database derivato (o le modifiche, o il
  metodo per farle). Pubblicare `route.json`, `context-features.json` e il codice della
  build è il modo in cui il progetto lo fa.

### Regione del Veneto — IODL 2.0

- Il Geoportale dichiara i dati IDT-RV sotto **Italian Open Data License 2.0**: libera
  consultazione, estrazione, riproduzione e modifica, anche per fini commerciali.
- Obblighi principali: indicare **fonte e nome del licenziante**, includere dove possibile
  un link alla licenza (https://www.dati.gov.it/content/italian-open-data-license-v20), non
  far credere a un'approvazione ufficiale, non usare i dati in modo fuorviante. Nessun
  obbligo di condividere allo stesso modo (*share-alike*).
- **Formula richiesta** dalla Regione per ogni pubblicazione, diffusione web o
  divulgazione (decreto del dirigente regionale n. 16 del 23/07/2012): **"Regione del
  Veneto – L.R. n. 28/76 - Formazione della Carta Tecnica Regionale"**. Il progetto la usa
  in `ui_track.json` e in [ATTRIBUZIONI.md](../../ATTRIBUZIONI.md).
- Eccezioni segnalate dalla stessa pagina: dati di altri enti seguono la licenza della loro
  scheda; le ortofoto "it2000" sono consultabili ma **non riproducibili**. Il progetto non
  usa ortofoto.

### Poly Haven — CC0 1.0

Pubblico dominio di fatto: nessuna attribuzione obbligatoria, ridistribuzione e uso
commerciale permessi. Fuori dalla CC0 restano logo, render d'esempio e testi del sito.

### Codice e risultati — GPL-3.0-or-later

- Il codice è GPL-3.0-or-later ([LICENSE](../../LICENSE)).
- Secondo le FAQ della GPL, l'**output** di un programma in generale non è coperto dalla
  licenza del programma, salvo che contenga parti del programma stesso
  (https://www.gnu.org/licenses/gpl-faq.html#GPLOutput,
  https://www.gnu.org/licenses/gpl-faq.html#WhatCaseIsOutputGPL). Il KN5 e il `.blend`
  rilasciati sono risultati della build: contengono geometria derivata da OSM (Produced
  Work, attribuzione ODbL), quote derivate dai DTM regionali (attribuzione IODL), texture
  derivate da CC0 e texture originali o procedurali. La licenza con cui l'autore distribuisce
  questi risultati **non è dichiarata** in modo esplicito nel repository (da verificare).

### Marchi

"Assetto Corsa" è un marchio dei rispettivi titolari. Il progetto non è affiliato né
approvato da Kunos Simulazioni o 505 Games ([licensing.md](../licensing.md)).

## 4.7 Che cosa va nel repository pubblico

Decisione per `track-sources/mizzole-castagne/` nel repository
`https://github.com/Madlost87/tracciatoac`:

| File | Pubblicabile | Motivo | Avviso richiesto |
|---|---|---|---|
| `route.json` | **sì** | ODbL permette la ridistribuzione; pubblicarlo soddisfa §4.6 | ODbL 1.0 + "© OpenStreetMap contributors" |
| `context-features.json` | **sì** | come sopra | come sopra |
| `dtm/*.asc` (5) | **sì** | IODL 2.0 (scheda metadati + condizioni del Geoportale) | formula Regione del Veneto + link IODL 2.0 |
| `lidar-coverage.geojson` | **sì** | IODL 2.0 | come sopra |
| `lidar-metadata.xml` | **sì** | scheda pubblica, documenta la licenza; solo contatti istituzionali | — |
| `background-20m.asc` | **sì** | elaborazione del DTM 25 m regionale, permessa da IODL 2.0 (scheda del dataset da verificare) | formula Regione + "riproiettato e ricampionato" |
| `background-provenance.json` | **sì** | nota del progetto | — |
| `regional-roads.geojson` | **sì** | IODL 2.0 (scheda `r_veneto:c01070240012_ElementoStradale`); obbligatorio per la build | formula Regione + link IODL 2.0 |
| `guardrails.json` | **sì**, con la riserva di §4.5 | nota del progetto, come gli `assets/mizzole-*-streetview.json` già pubblicati | — |
| `moduli-bordo-strada.blend` | **non così com'è** | contiene un percorso assoluto del PC di sviluppo (cartella utente); origine del modello non documentata. Da pubblicare solo dopo averlo ripulito e risalvato, o rigenerato | — |
| `materials/ASPHALT-SOURCE.txt` | **sì** | nota di provenienza | — |
| `materials/asphalt_02_diff_1k.png` | **sì** (facoltativo) | CC0; è solo un ripiego | facoltativo: Poly Haven, CC0 |
| `materials/asphalt_02_diff_4k.jpg` | **no** | originale Poly Haven non modificato, 11 MB, non letto dal codice: link | — |

Se `moduli-bordo-strada.blend` non viene pubblicato, `guardrails.json` deve restare fuori
anch'esso, altrimenti la build si ferma; in quel caso però saltano anche i guardrail di
`assets/mizzole-guardrails-streetview.json` (§4.2).

## 4.8 Cosa non è incluso e perché

- **Originali Poly Haven** (`textures/polyhaven/`, `vegetation/polyhaven/`, ~410 MB):
  la licenza CC0 ne permetterebbe la pubblicazione, ma sono grandi e si riscaricano dai
  link di §4.3. Servono solo per rigenerare le texture di `assets/`, già nel repository.
- **Immagini Google** (Street View, Maps, Earth): mai salvate né incluse (§4.5).
- **File di Assetto Corsa e di terzi** (KN5, texture, `surfaces.ini` di sistema, SDK):
  esclusi per regola del progetto ([licensing.md](../licensing.md)); `.gitignore` blocca
  `*.kn5`, `*.dds`, `*.fbx`. Il KN5 del tracciato è pubblicato solo dentro
  `release/actx_mizzole_castagne.zip`.
- **File di build e configurazioni locali** (`build/`, `*.local.json`): contengono percorsi
  personali e risultati rigenerabili.
- **Script di estrazione** di `route.json`, `context-features.json`,
  `regional-roads.geojson` e di riproiezione dello sfondo: non conservati (da
  verificare); §4.9 spiega come ottenere gli stessi dati.
- **Ortofoto**: non usate. Quelle regionali "it2000" non sono riproducibili.

## 4.9 Ottenere gli stessi dati per un'altra strada

Il procedimento generale è nel capitolo [06-replicare-un-altro-tracciato.md](06-replicare-un-altro-tracciato.md);
qui ci sono solo i dati. Prima di usare qualunque fonte, leggerne la licenza e annotarla in
`ATTRIBUZIONI.md`.

### 1. Il percorso (`route.json`)

1. Su https://www.openstreetmap.org trova gli id delle way dal punto di partenza a quello
   di arrivo e, se serve, i nodi di inizio e fine ([osm-import.md](../osm-import.md) §1).
2. Scarica le way con il comando del progetto (invia solo gli id, User-Agent generico):
   `ac-track-exporter osm-fetch --way <id1>,<id2>,... --out strada.osm.json`;
   oppure con una query Overpass del tipo `[out:json]; way(id:<id1>,<id2>); out geom;`.
   Rispetta le regole d'uso del server Overpass (poche richieste, niente scraping).
3. Scrivi `route.json` con almeno `node_ids` (nodi in ordine di marcia),
   `coordinates` (**[lon, lat]** per ogni nodo, stesso ordine) e `way_ids`; aggiungi
   `attribution` e `source_timestamp`. Lo script usato per Mizzole non è nel repository:
   la concatenazione delle way per id, con taglio ai nodi di inizio e fine, è quella di
   `build_route()` in [route.py](../../src/ac_track_exporter/geo/route.py), usata anche da
   `osm-centerline`.

### 2. Il contesto (`context-features.json`, facoltativo)

Query Overpass su un riquadro intorno alla strada (qualche centinaio di metri), per esempio
`way["building"](S,O,N,E); way["barrier"~"^(wall|retaining_wall|fence|hedge)$"](S,O,N,E); way["landuse"](S,O,N,E);`
con `out tags geom;`, poi conversione in una lista di oggetti `{id, tags, coordinates}`
con coordinate [lon, lat]. È un database derivato ODbL.

### 3. Le quote (DTM)

- **Veneto**: Geoportale IDT-RV 2.0 (https://idt2.regione.veneto.it). Scarica il quadro
  d'unione `rv:c0101071_lidar5m` (WFS, Shapefile o GeoJSON), individua le tessere che
  coprono la strada più un margine, scarica le tessere DTM LIDAR 5 m (pagina di download da
  verificare) e salvale in `dtm/` come ESRI ASCII. Conserva la scheda metadati.
- **Altre regioni**: molte regioni e province autonome pubblicano DTM LiDAR da 1–5 m sui
  propri geoportali (per esempio Friuli Venezia Giulia su IRDAT, Lombardia, Toscana,
  Piemonte, Emilia-Romagna, Trento, Bolzano): **licenze, formati e sistemi di riferimento
  da verificare caso per caso**. Il Geoportale Nazionale del Ministero dell'Ambiente ha
  rilievi LiDAR per alcune aree (condizioni d'uso da verificare).
- **Copertura nazionale**: **TINITALY/1.1** dell'INGV, 10 m, GeoTIFF in UTM 32N WGS84,
  licenza CC BY 4.0 con citazione Tarquini et al. (2023), DOI 10.13127/tinitaly/1.1
  (https://tinitaly.pi.ingv.it). Per sfondi molto lontani, Copernicus DEM GLO-30 (30 m;
  licenza e formula di attribuzione da verificare).
- **Adattare il codice**: la build legge ESRI ASCII (`.asc`) e converte WGS84 nel Fuso 12
  del Veneto ([build_real_road.py:90-100](../../scripts/build_real_road.py#L90)). Per un
  altro sistema (UTM 32/33, Gauss-Boaga, RDN2008 Fuso 6 ecc.) vanno cambiati meridiano e
  falso est, oppure si riproiettano i dati prima, con GDAL o pyproj, come è stato fatto
  per lo sfondo. Un GeoTIFF va convertito in ESRI ASCII (per esempio
  `gdal_translate -of AAIGrid`).

### 4. Lo sfondo (`background-20m.asc`, facoltativo)

DTM più grossolano (25 m regionale, TINITALY, Copernicus) ritagliato su qualche chilometro
intorno alla strada, riproiettato nello stesso sistema delle tessere e salvato come ESRI
ASCII; registrare in `background-provenance.json` fonte, sistemi di partenza e arrivo,
cella e operazione di trasformazione (come nel file di Mizzole).

### 5. Le larghezze (`regional-roads.geojson`)

- **Veneto**: layer WFS `rv:c01070240012_elementostradale`, richiesta GetFeature con
  `outputFormat=application/json`, `srsName=EPSG:4326` e un `bbox` intorno alla strada;
  serve il campo `c_largh`.
- **Altre regioni**: i Database Topografici regionali spesso hanno un "elemento stradale"
  con una classe di larghezza, con nomi di campo diversi (da verificare). In mancanza, il
  tag OSM `width`, misure con la rotella o su ortofoto con licenza adatta. Il file è
  obbligatorio per la build: senza dati regionali si può creare un GeoJSON con le linee
  della strada e `c_largh` scelto a mano, oppure modificare
  [build_real_road.py:120-147](../../scripts/build_real_road.py#L120).

### 6. Texture, vegetazione, guardrail

- Texture e modelli CC0: Poly Haven (https://polyhaven.com) o altre fonti CC0, poi
  [prepare_surface_textures.py](../../scripts/prepare_surface_textures.py) e
  [bake_vegetation_impostors.py](../../scripts/bake_vegetation_impostors.py).
- Guardrail, recinzioni, arredo e segnaletica: rilievo proprio (sopralluogo, foto proprie
  o fonti aperte), annotato nei JSON di [11-file-di-rilievo.md](11-file-di-rilievo.md).
  Vedi la riserva di §4.5 sull'uso di Street View.
- Libreria `moduli-bordo-strada.blend`: un `.blend` con oggetti mesh i cui nomi
  coincidono con il campo `profile` dei JSON; il modulo è lungo 2 m lungo X
  ([roadside_adapter.py:71-82](../../src/ac_track_exporter/addon/roadside_adapter.py#L71)).

## 4.10 Fonti consultate

Pagine lette il 5 dicembre 2026.

- Regione del Veneto, condizioni di utilizzo del Geoportale (IODL 2.0, formula di
  attribuzione, ortofoto): https://www.regione.veneto.it/web/ambiente-e-territorio/condizioni-di-utilizzo-geoportale
- Regione del Veneto, nuova piattaforma IDT-RV 2.0: https://www.regione.veneto.it/web/ambiente-e-territorio/geoportale
- Scheda metadati "Quadro Unione DTM 5 metri da voli Lidar": https://idt2.regione.veneto.it/geoportal/rest/document?id=r_veneto%3Ac0101071_Lidar5m
- Scheda metadati "Rete stradale derivata da DataBase strati prioritario in scala 1:10.000": https://idt2.regione.veneto.it/geoportal/rest/document?id=r_veneto%3Ac01070240012_ElementoStradale
- Schema del layer stradale (WFS DescribeFeatureType): https://idt2-geoserver.regione.veneto.it/geoserver/wfs?service=WFS&version=1.0.0&request=DescribeFeatureType&typeName=rv:c01070240012_elementostradale
- Regione del Veneto, pagina "Il modello digitale del terreno" (DTM 25 m; al 5/12/2026 non raggiungibile, contenuto letto dai risultati di ricerca): https://www.regione.veneto.it/web/agricoltura-e-foreste/modello-digitale-del-terreno
- Italian Open Data License 2.0: https://www.dati.gov.it/content/italian-open-data-license-v20
- OpenStreetMap, copyright e licenza: https://www.openstreetmap.org/copyright
- ODbL 1.0: https://opendatacommons.org/licenses/odbl/1-0/
- OSMF, linee guida di attribuzione: https://osmfoundation.org/wiki/Licence/Attribution_Guidelines
- OSMF, linea guida sui Produced Work: https://osmfoundation.org/wiki/Licence/Community_Guidelines/Produced_Work_-_Guideline
- Poly Haven, licenza: https://polyhaven.com/license
- Google Maps/Google Earth, termini aggiuntivi: https://www.google.com/help/terms_maps/
- Google, Geo Guidelines: https://about.google/brand-resource-center/products-and-services/geo-guidelines/
- GNU GPL FAQ: https://www.gnu.org/licenses/gpl-faq.html
- TINITALY: https://tinitaly.pi.ingv.it

---

[← Architettura](03-architettura.md) · [Indice](../../README.md#manuale) · [Costruire il tracciato →](05-costruire-il-tracciato.md)
