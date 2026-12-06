# 3. Architettura

[← Storia e metodo](02-storia-e-metodo.md) · [Indice](../../README.md#manuale) · [Dati e fonti →](04-dati-e-fonti.md)

Questo capitolo spiega come è fatto il progetto: quali moduli ci sono, che strada fanno i dati
dal percorso OpenStreetMap al file `.kn5`, in che ordine lavora la build e quali scelte di
fondo (ADR) la reggono. Per i dettagli del file KN5 e della cartella del tracciato vedi il
[capitolo 9](09-formato-kn5-e-pacchetto-ac.md); per lanciare la build, il
[capitolo 5](05-costruire-il-tracciato.md).

I riferimenti a righe di codice (`file:riga`) valgono per la versione `0.1.0.dev0` del
pacchetto ([pyproject.toml](../../pyproject.toml)).

## 3.1 Il quadro in una pagina

```mermaid
flowchart TD
    subgraph IN["Dati di ingresso"]
        R["route.json<br/>(percorso OSM)"]
        D["dtm/*.asc + background-20m.asc<br/>(DTM Regione del Veneto)"]
        RR["regional-roads.geojson<br/>(classi di larghezza)"]
        C["context-features.json<br/>(edifici, muri, vigneti OSM)"]
        G["guardrails.json"]
        SV["assets/mizzole-*-streetview.json<br/>(rilievo Street View)"]
        A["assets/ (texture, impostor, mizzole-csp.ini)"]
    end
    subgraph PURE["Fase 1 — geometria descritta in Python (SceneSpec)"]
        CL["geo/: centerline, quote, larghezze"]
        RB["geo/road_builder: carreggiata, banchine, helper"]
        T["terreno + addon/terrain_adapter (stitch_ground)"]
        CTX["context / scenery / segnaletica / distant props"]
    end
    subgraph BL["Fase 2 — scena Blender (bpy)"]
        BS["build_scene(): oggetti, materiali, empty AC_*"]
        AD["addon/*_adapter.py: guardrail, muri, evento,<br/>recinzioni, arredo, vegetazione, orizzonte, collisioni"]
        COL["addon/blender_adapter.collect_document()"]
    end
    subgraph OUT["Fase 3 — export in Python puro"]
        V["validation/rules.py"]
        W["kn5/writer.py"]
        P["track/package.py + manifest"]
        X["extension/ext_config.ini (CSP)"]
    end
    R --> CL
    D --> CL
    RR --> CL
    CL --> RB --> T --> CTX
    C --> CTX
    SV --> CTX
    CTX --> BS --> AD --> COL
    G --> AD
    SV --> AD
    A --> AD
    COL -->|Kn5Document| V --> W --> P --> X
    P --> PKG["build/.../actx_mizzole_castagne/<br/>(cartella pronta per content/tracks)"]
    AD --> BLEND["actx_mizzole_castagne.blend"]
```

In parole: tutto parte da un percorso OSM e da griglie di quota; il codice Python costruisce
una descrizione astratta della scena (`SceneSpec`); Blender la trasforma in oggetti veri e ci
aggiunge la scenografia; poi un *adapter* rilegge la scena, la converte in un modello
intermedio indipendente da Blender (`Kn5Document`) e un writer scritto da zero in Python
produce il KN5 e il resto della cartella.

## 3.2 Le scelte di fondo

Le decisioni architetturali sono registrate come ADR in [docs/decisions/](../decisions/).
Quelle che contano di più per capire il codice:

| ADR | Decisione | Conseguenza pratica |
|---|---|---|
| [0001](../decisions/0001-native-kn5-writer.md) | Scrivere il KN5 direttamente in Python invece di automatizzare ksEditor | Nessun binario Kunos o modificato nella catena; la build gira anche senza interfaccia |
| [0002](../decisions/0002-kn5-v5-first-target.md) | Scrivere solo KN5 **v5**; leggere v5 e v6 | `SUPPORTED_WRITE_VERSIONS = {5}` ([constants.py:19](../../src/ac_track_exporter/kn5/constants.py#L19)) |
| [0003](../decisions/0003-pure-writer-separation.md) | Writer puro + adapter Blender sottile | Il writer, il validatore e il pacchetto si testano con pytest senza Blender |
| [0004](../decisions/0004-project-license.md) | Licenza GPL-3.0-or-later per tutto il repository | Compatibile con Blender e con le fonti GPL studiate |
| [0005](../decisions/0005-textures-and-dds.md) | Texture PNG o DDS già pronte, nessun encoder DDS | Il KN5 contiene PNG senza mipmap (vedi [cap. 9](09-formato-kn5-e-pacchetto-ac.md#93-texture)) |
| [0006](../decisions/0006-triangulation.md) | Triangolare una **copia** valutata della mesh con bmesh | La scena dell'utente non viene mai modificata dall'export |
| [0007](../decisions/0007-coordinate-conversion.md) | Conversione `(x, z, −y)`, gerarchia appiattita | Tutte le mesh sono figlie dirette della radice, in spazio mondo AC |
| [0008](../decisions/0008-golden-file-testing.md) | File golden generati dal progetto | `tests/golden/actx_demo_ring.kn5` blocca cambiamenti involontari dei byte |
| [0010](../decisions/0010-configuration.md) | Configurazione in JSON (`ac_track.json`) più proprietà Blender | I percorsi personali vanno in file `*.local.json`, ignorati da git |
| [0011](../decisions/0011-openstreetmap-source.md), [0012](../decisions/0012-local-projection.md) | Planimetria da OSM per id di way; proiezione Transverse Mercator locale | Coordinate piccole (qualche km) e precise in float32 |
| [0013](../decisions/0013-offline-terrain-prototype.md), [0014](../decisions/0014-real-road-joins-and-event.md), [0015](../decisions/0015-grip-and-collisions.md) | Terreno da DTM offline, raccordo vincolato strada-terreno, grip e collisioni | Banchina `VERGE`, erba a 0.74, una sola mesh di collisione invisibile |

### Blender come "ospite" della geometria, writer in Python puro

È la scelta che dà forma a tutto il resto ([ADR 0001](../decisions/0001-native-kn5-writer.md)
e [0003](../decisions/0003-pure-writer-separation.md)):

- **Blender** serve per quello che sa fare bene: tenere una scena 3D, triangolare, calcolare
  normali e tangenti (MikkTSpace), fare ray-cast sul terreno per appoggiare oggetti, salvare
  un `.blend` che si può aprire e ispezionare. Le funzioni che lo usano stanno in
  `src/ac_track_exporter/addon/` e negli script in `scripts/`.
- **Il formato KN5** è scritto da codice che non importa `bpy`: il modello intermedio
  ([core/model.py](../../src/ac_track_exporter/core/model.py)), la conversione delle
  coordinate ([core/coords.py](../../src/ac_track_exporter/core/coords.py)), il baking delle
  mesh ([core/geometry.py](../../src/ac_track_exporter/core/geometry.py)), il writer
  ([kn5/writer.py](../../src/ac_track_exporter/kn5/writer.py)), il validatore e il
  pacchetto. Il pacchetto non ha dipendenze esterne (`dependencies = []` in
  [pyproject.toml](../../pyproject.toml)), perché lo stesso codice deve girare nel Python
  incluso in Blender.
- Il confine tra i due mondi è un'unica funzione:
  [`collect_document()`](../../src/ac_track_exporter/addon/blender_adapter.py#L186), che legge
  la scena e restituisce un `Kn5Document`. Da lì in poi nessun dato Blender passa oltre.

Vantaggi concreti: oltre 200 test girano con pytest senza Blender; il KN5 si può
rileggere e confrontare con un reader indipendente ([kn5/reader.py](../../src/ac_track_exporter/kn5/reader.py));
un errore di serializzazione si trova con un test unitario, non in gioco.

## 3.3 Struttura del repository

| Percorso | Contenuto |
|---|---|
| `src/ac_track_exporter/` | il pacchetto Python (anche add-on Blender), descritto sotto |
| `scripts/` | build del tracciato, generazione di texture e impostor, render di controllo, rilascio |
| `assets/` | texture e atlanti originali o derivati da CC0, file di rilievo Street View, configurazione CSP |
| `tests/` | `unit/` (18 file), `integration/` (4 file), `blender/run_blender_tests.py`, `golden/`, `fixtures/` |
| `docs/` | specifiche (formato KN5, coordinate, validazione), ADR, rapporti di prova, questo manuale |
| `examples/minimal_track/` | esempio di `ac_track.json` per il circuito demo |
| `projects/` | file di progetto della build (es. `mizzole-castagne.json`) |
| `track-sources/` | dati di ingresso pubblicabili della strada (vedi [cap. 4](04-dati-e-fonti.md)) |
| `release/` | zip del tracciato e del progetto Blender, `SHA256SUMS.txt`, [LEGGIMI.md](../../release/LEGGIMI.md) |
| `build/`, `dist/`, `ac_backups/` | uscite locali, **ignorate da git** ([.gitignore](../../.gitignore)) |

### Il pacchetto `src/ac_track_exporter/`

| Sottopacchetto / modulo | Ruolo | Usa Blender? |
|---|---|---|
| `core/model.py` | modello intermedio: `Kn5Document`, `Material`, `MeshNode`, `DummyNode`, `Vertex`, `TrackMetadata` | no |
| `core/coords.py` | conversione Blender → AC di punti, matrici e UV | no |
| `core/geometry.py` | `MeshSource` → nodi mesh: conversione, deduplicazione, divisione oltre 65.536 vertici | no |
| `core/config.py` | lettura di `ac_track.json` (schema 1, chiavi sconosciute rifiutate) | no |
| `core/diagnostics.py` | `Report` con tre gravità: ERROR, WARNING, HINT | no |
| `kn5/` | `binary.py` (primitive little-endian con controlli), `writer.py`, `reader.py` (diagnostico, indipendente), `presets.py` (materiale `ksPerPixel`), `constants.py` | no |
| `validation/rules.py` | regole su helper, superfici, mesh, materiali, scala | no |
| `geo/` | `osm.py` (lettura OSM, download Overpass su richiesta), `route.py` (concatena le way), `projection.py` (Transverse Mercator), `centerline.py` (asse campionato e levigato), `dtm.py` (griglie ESRI ASCII), `road_builder.py` (carreggiata, banchine, helper) | no |
| `track/` | `package.py` (cartella del tracciato e manifest), `surfaces.py` (`surfaces.ini`), `ui.py` (`ui_track.json`), `images.py` (PNG e mappe dall'alto), `install.py` (installazione sicura), `road_markings.py`, `mizzole_lighting.py` (luci CSP), generatori di texture originali (`surface_textures.py`, `sample_textures.py`, `tree_cutouts.py`, `vine_texture.py`, `props_atlas.py`) | no |
| `scenespec.py` | `SceneSpec`: descrizione astratta di mesh, helper e texture in spazio Blender | no |
| `pipeline.py` | `validate → stop se errori → write_package → rilettura del KN5` | no |
| `cli.py` | riga di comando `ac-track-exporter` | no |
| `demo.py` | circuito procedurale "ACTX Demo Ring" usato da test e golden | no |
| `addon/blender_adapter.py` | **l'unico punto** in cui la scena Blender diventa `Kn5Document` | sì (`bpy`, `bmesh`) |
| `addon/*_adapter.py`, `sample_section.py`, `impostors.py` | scenografia: terreno, contesto OSM, alberi, guardrail, muri, recinzioni, arredo, vegetazione, orizzonte, sfondo, evento, collisioni | sì (`bpy` e/o `mathutils`) |
| `addon/__init__.py`, `operators.py`, `panels.py`, `properties.py` | interfaccia dell'add-on (pannello "AC Track") | sì |
| `__init__.py`, `blender_manifest.toml` | metadati dell'add-on (`bl_info`) e dell'estensione Blender 4.2+ | — |

Nota: alcuni adapter (`terrain_adapter`, `context_adapter`, `scenery_adapter`) non toccano la
scena ma usano `mathutils` (triangolazione vincolata, BVH), che esiste solo nel Python di
Blender. Per questo l'intera build del tracciato reale gira dentro Blender, anche nelle fasi
che lavorano solo sulla `SceneSpec`.

## 3.4 Cosa gira dentro Blender e cosa no

| Gira nel Python del venv (`.venv\Scripts\python.exe`) | Gira dentro Blender (`blender --background --python ...`) |
|---|---|
| `python -m ac_track_exporter.cli ...` (tutti i sottocomandi) | `scripts/build_real_road.py` (la build del tracciato) |
| `scripts/make_release.py`, `scripts/finalize_real_road.py` | `scripts/build_scene_blend.py`, `scripts/blender_export.py` |
| `scripts/update_golden.py` | `scripts/render_kn5_views.py`, `render_sample_section.py`, `render_horizon_check.py`, `scan_sky_holes.py` |
| `pytest`, `ruff`, `mypy` | `scripts/bake_vegetation_impostors.py`, `make_roadside_textures.py`, `prepare_surface_textures.py` (usano il numpy di Blender) |
| | `tests/blender/run_blender_tests.py` (lanciato da `tests/integration/test_blender_headless.py` se Blender è disponibile) |
| | l'add-on (pannello "AC Track") |

Gli script eseguiti in Blender non vedono il venv: chiamano `bootstrap()`
([scripts/_bootstrap.py](../../scripts/_bootstrap.py)), che aggiunge `src/` al `sys.path`, e
leggono i propri argomenti dopo `--` sulla riga di comando (`script_args()`).

## 3.5 I dati di ingresso

| Ingresso | Dove | Letto da | Per cosa |
|---|---|---|---|
| `route.json` | `source_dir` del progetto | [build_real_road.py:75](../../scripts/build_real_road.py#L75) | coordinate dei nodi OSM in ordine, id delle way |
| `dtm/*.asc` | `source_dir/dtm/` | [build_real_road.py:86](../../scripts/build_real_road.py#L86) | quote LiDAR 5 m (Fuso 12, falso est 3.000.000 m) |
| `background-20m.asc` | `source_dir` (facoltativo) | [build_real_road.py:87-88](../../scripts/build_real_road.py#L87) | terreno di sfondo dove il LiDAR non copre |
| `regional-roads.geojson` | `source_dir` | [build_real_road.py:120](../../scripts/build_real_road.py#L120) | classi di larghezza della viabilità regionale (`c_largh`) |
| `context-features.json` | `source_dir` (facoltativo) | [build_real_road.py:251-256](../../scripts/build_real_road.py#L251) | edifici, muri, vigneti da OSM |
| `guardrails.json` | `source_dir` | `place_guardrails()` ([roadside_adapter.py:18](../../src/ac_track_exporter/addon/roadside_adapter.py#L18)) | guardrail iniziali |
| `materials/asphalt_02_diff_1k.png` | `source_dir` (facoltativo) | [build_real_road.py:286](../../scripts/build_real_road.py#L286) | ripiego per l'asfalto se manca `assets/surfaces/road_provincial.png` |
| `mizzole-markings-streetview.json` | `assets/` | [build_real_road.py:264](../../scripts/build_real_road.py#L264) | segnaletica orizzontale |
| `mizzole-guardrails-streetview.json`, `mizzole-fences-streetview.json`, `mizzole-furniture-streetview.json` | `assets/` | `roadside_adapter`, `fence_adapter`, `furniture_adapter` | guardrail, recinzioni, arredo (formato: [cap. 11](11-file-di-rilievo.md)) |
| texture e impostor | `assets/surfaces/`, `assets/props/`, `assets/vegetation/` | build e adapter | asfalto, prato, banchina, muri, recinzioni, alberi |
| `mizzole-csp.ini` | `assets/` | [build_real_road.py:421](../../scripts/build_real_road.py#L421) | parte fissa di `extension/ext_config.ini` |

Il file di progetto (`projects/mizzole-castagne.json`) dice dove sono gli ingressi e dove
scrivere: `source_dir` e `output_dir` sono risolti **rispetto alla cartella del file di
progetto** ([build_real_road.py:69-73](../../scripts/build_real_road.py#L69)); `slug` e
`name` diventano nome della cartella e nome in gioco; `tracks_dir` è facoltativo e serve solo
a precompilare il pannello dell'add-on. Origine e licenze di ogni file: [cap. 4](04-dati-e-fonti.md).

## 3.6 L'ordine della build

`scripts/build_real_road.py` è uno script lineare: ogni fase usa il risultato della
precedente e l'ordine conta (per esempio le recinzioni cercano il terreno già cucito, la
vegetazione evita muri e recinzioni già posati, le collisioni guardano gli oggetti già creati).

### Fase 1 — geometria astratta (`SceneSpec`)

| # | Righe | Cosa succede |
|---|---|---|
| 1 | [65-81](../../scripts/build_real_road.py#L65) | legge il progetto e `route.json`; costruisce la `Route` (A→B, non chiusa) |
| 2 | [83](../../scripts/build_real_road.py#L83) | `centerline_from_route`: asse campionato ogni **2 m**, levigatura gaussiana σ 4 m |
| 3 | [86-109](../../scripts/build_real_road.py#L86) | quote dal DTM sul Fuso 12, levigate con σ 5 m; poi `repair_bumps` corregge **solo le buche** (raggio verticale sotto `bump_min_radius_m`, 100 m: a Mizzole 8 tratti, 548 m, dove il LiDAR prende un fosso o una scarpata accanto all'asfalto), lasciando identico il resto del profilo; poi i tratti di `continuous_grade_m` e `forced_grade_m` del progetto ([cap. 5](05-costruire-il-tracciato.md) §15); la quota del primo punto diventa lo zero (`datum`) |
| 4 | [120-147](../../scripts/build_real_road.py#L120) | larghezze: classe regionale entro 15 m (1→3,2 m, 2→4,5, 3→6,5, 4→8,5; ripiego 4,5), tratto di Via Bisano a 2,8 m tra 3100 e 4890 m, levigatura σ 8 m, poi **× 1,5** |
| 5 | [148-149](../../scripts/build_real_road.py#L148) | `road_scene`: `1ROAD_main`, banchine da 0,6 m, nessuna barriera, helper a 0,4 m |
| 6 | [150-195](../../scripts/build_real_road.py#L150) | sposta gli helper: `AC_PIT_0` a 31 m, `AC_START_0` e `AC_HOTLAP_START_0` a 34 m (ruotati di 180°, vedi [cap. 9](09-formato-kn5-e-pacchetto-ac.md#97-conversione-delle-coordinate)), via cronometrata `AC_AB_START` a 60 m, arrivo `AC_AB_FINISH` 100 m prima della fine |
| 7 | [198-242](../../scripts/build_real_road.py#L198) | terreno a griglia (20 m fino a 1 km dalla strada se c'è lo sfondo), poi `stitch_ground` lo cuce ai bordi esterni delle banchine con una triangolazione vincolata |
| 8 | [249-257](../../scripts/build_real_road.py#L249) | contesto OSM (`open_context`) e scenografia leggera (`light_scenery`) |
| 9 | [258-277](../../scripts/build_real_road.py#L258) | segnaletica orizzontale dal rilievo (`build_markings`) |
| 10 | [278-307](../../scripts/build_real_road.py#L278) | texture delle superfici; UV dell'asfalto allineate alla strada, una ripetizione ogni 16 m |
| 11 | [308-310](../../scripts/build_real_road.py#L308) | oggetti lontani (`add_distant_props`) |

### Fase 2 — scena Blender

| # | Righe | Cosa succede |
|---|---|---|
| 12 | [313-319](../../scripts/build_real_road.py#L313) | `build_scene(spec)` ([build_scene_blend.py:32](../../scripts/build_scene_blend.py#L32)): scena vuota metrica, immagini *packed*, un materiale Principled per texture, oggetti ed empty `AC_*` |
| 13 | [322-328](../../scripts/build_real_road.py#L322) | collega l'alfa delle texture nei materiali ritagliati (vite, alberi) |
| 14 | [329-338](../../scripts/build_real_road.py#L329) | variazioni delle superfici, sfondo di boschi e campi, guardrail, muri a secco |
| 15 | [339](../../scripts/build_real_road.py#L339) | partenza e arrivo: portali, scacchi, barriere, semaforo (`build_event`) |
| 16 | [340-344](../../scripts/build_real_road.py#L340) | rifinitura dei primi ~500 m (`refine_sample_section`) |
| 17 | [345-352](../../scripts/build_real_road.py#L345) | recinzioni e arredo dal rilievo Street View |
| 18 | [353-356](../../scripts/build_real_road.py#L353) | vegetazione a impostor (`impostor_vegetation`) |
| 19 | [357-366](../../scripts/build_real_road.py#L357) | "gonna" dell'orizzonte fino a ~8 km (`horizon_skirt`) |
| 20 | [367-370](../../scripts/build_real_road.py#L367) | mesh di collisione invisibile `1WALL_proxy` (`collision_proxies`) |
| 21 | [371-380](../../scripts/build_real_road.py#L371) | smoothing solo su strada, prati e orizzonte; le banchine diventano `1VERGE_L` e `2VERGE_R` |

### Fase 3 — export

| # | Righe | Cosa succede |
|---|---|---|
| 22 | [381-386](../../scripts/build_real_road.py#L381) | metadati (`TrackMetadata`) e `collect_document()`: la scena diventa `Kn5Document` |
| 23 | [391-397](../../scripts/build_real_road.py#L391) | i materiali ritagliati passano a `ksPerPixelAT` con alpha-to-coverage |
| 24 | [398](../../scripts/build_real_road.py#L398) | `hide_proxies`: i nodi `1WALL_proxy` diventano non renderizzabili e senza ombre |
| 25 | [403-408](../../scripts/build_real_road.py#L403) | superfici fisiche personalizzate: `GRASS` 0.74, `VERGE` 0.88 |
| 26 | [410-411](../../scripts/build_real_road.py#L410) | `export_package`: validazione, scrittura della cartella, rilettura del KN5 |
| 27 | [412-428](../../scripts/build_real_road.py#L412) | solo per lo slug `actx_mizzole_castagne`: scrive `extension/ext_config.ini` (modello `assets/mizzole-csp.ini` + luci) e aggiorna l'hash nel manifest |
| 28 | [431-435](../../scripts/build_real_road.py#L431) | salva `mizzole_castagne.centerline.json` e `width-profile.local.json` |
| 29 | [436-453](../../scripts/build_real_road.py#L436) | precompila il pannello dell'add-on (se registrato), centra la vista, salva `<slug>.blend` |
| 30 | [454-493](../../scripts/build_real_road.py#L454) | scrive `build-summary.local.json` (lunghezze, pendenze, statistiche di ogni fase, profilo altimetrico) |

Due cose da notare. Primo: il `.blend` è salvato **dopo** l'export, quindi contiene la scena
completa, proxy di collisione compresi, ma non le modifiche fatte al `Kn5Document` nelle fasi
23–25 (shader `ksPerPixelAT`, nodi non renderizzabili, superfici). Esportarlo di nuovo con
l'add-on non dà lo stesso KN5: vedi [cap. 9](09-formato-kn5-e-pacchetto-ac.md#914-ladd-on-blender)
e [cap. 8](08-progetto-blender.md). Secondo: la fase 27 dipende dallo slug scritto nel codice;
per un altro tracciato la configurazione CSP va gestita a parte (vedi
[cap. 6](06-replicare-un-altro-tracciato.md)).

Uscite nella cartella `output_dir`:

```text
<output_dir>/
├── actx_mizzole_castagne/              cartella del tracciato (cap. 9)
├── actx_mizzole_castagne.blend         progetto Blender, texture incluse
├── mizzole_castagne.centerline.json    asse: 3701 campioni ~2 m, 7368,5 m in pianta
├── width-profile.local.json            larghezze stimate per campione
└── build-summary.local.json            riepilogo della build
```

## 3.7 Dalla scena al pacchetto

Il percorso dei dati dopo la fase 2 è lo stesso per la build, per l'add-on e per lo script
headless [blender_export.py](../../scripts/blender_export.py):

```text
scena Blender
  │  collect_document()           addon/blender_adapter.py:186
  │    - oggetti ordinati per nome; "__nome" e oggetti nascosti esclusi
  │    - AC_* devono essere empty -> DummyNode
  │    - per ogni mesh: copia valutata, triangolata (bmesh), UV copiate,
  │      tangenti MikkTSpace -> MeshSource (ancora in spazio Blender)
  │    - bake_mesh(): conversione in spazio AC, dedup, divisione _SUB<n>
  ▼
Kn5Document  (core/model.py: textures, materials, root DummyNode)
  │  export_package()             pipeline.py:38
  │    1. validate_document()     validation/rules.py:213  -> Report
  │    2. errori? -> ExportAborted, nessun file scritto
  │    3. write_package()         track/package.py:113
  │         build_files(): KN5, surfaces.ini, ui_track.json, PNG, manifest
  │    4. parse_kn5_file() sul KN5 scritto: conteggi uguali? (SELFCHECK)
  ▼
<output_dir>/<slug>/
```

`write_package` rifiuta di toccare una cartella esistente se non contiene il manifest
`ac_track_exporter.json`, e la sostituisce solo con `replace=True`
([package.py:120-129](../../src/ac_track_exporter/track/package.py#L120)). L'installazione nel
gioco è un passo separato ed esplicito ([pipeline.py:6-7](../../src/ac_track_exporter/pipeline.py#L6)).

Esiste anche un percorso **senza Blender**: `scenespec.scene_document()`
([scenespec.py:138](../../src/ac_track_exporter/scenespec.py#L138)) trasforma una `SceneSpec`
direttamente in `Kn5Document`. Lo usano il circuito demo e il sottocomando `road`; il test
Blender confronta i due percorsi (posizioni, triangoli, materiali, UV) per garantire che
l'adapter non introduca differenze.

## 3.8 La riga di comando

`ac-track-exporter` (o `python -m ac_track_exporter.cli`) non richiede Blender
([cli.py](../../src/ac_track_exporter/cli.py)). Codici di uscita: 0 ok, 1 errori di
validazione o export, 2 errori d'uso o di I/O.

| Sottocomando | Cosa fa | Righe |
|---|---|---|
| `inspect FILE.kn5 [--json]` | struttura di un KN5: versione, dimensione, nodi, mesh, vertici, triangoli, texture, materiali, albero | [31-48](../../src/ac_track_exporter/cli.py#L31) |
| `demo OUT_DIR [--slug] [--replace]` | costruisce il circuito procedurale "ACTX Demo Ring" | [51-70](../../src/ac_track_exporter/cli.py#L51) |
| `install PACKAGE_DIR --tracks-dir … --backup-dir … [--overwrite] [--apply]` | installa una cartella in `content/tracks`; senza `--apply` mostra solo il piano | [73-91](../../src/ac_track_exporter/cli.py#L73) |
| `osm-fetch --way ID … --out FILE` | scarica way OSM da Overpass (unico comando che usa la rete; invia solo gli id) | [105-121](../../src/ac_track_exporter/cli.py#L105) |
| `osm-centerline FILE.osm --way ID … --out FILE` | dal file OSM a un asse metrico (`--start-node`, `--end-node`, `--reverse`, `--width`, `--spacing`, `--smooth`) | [124-154](../../src/ac_track_exporter/cli.py#L124) |
| `road CENTERLINE OUT_DIR --slug --name` | da un asse a un pacchetto semplice: strada piatta di larghezza costante, banchine, barriere, helper | [157-183](../../src/ac_track_exporter/cli.py#L157) |

```powershell
# struttura del KN5 appena costruito
.\.venv\Scripts\python.exe -m ac_track_exporter.cli inspect build\mizzole-castagne\actx_mizzole_castagne\actx_mizzole_castagne.kn5
# circuito demo, utile per provare la catena senza dati geografici
.\.venv\Scripts\python.exe -m ac_track_exporter.cli demo build --replace
```

Il sottocomando `road` è il prototipo da cui è nata la build reale: non usa il DTM, il
profilo di larghezze né la scenografia. Per un tracciato come Mizzole serve
`scripts/build_real_road.py`.

## 3.9 Gli altri script

| Script | Dove gira | A cosa serve |
|---|---|---|
| [build_real_road.py](../../scripts/build_real_road.py) | Blender | la build completa (§3.6) |
| [build_scene_blend.py](../../scripts/build_scene_blend.py) | Blender | `build_scene()`; da solo crea la scena demo o una strada da un asse |
| [blender_export.py](../../scripts/blender_export.py) | Blender | export headless di un `.blend` aperto (`--config`, `--validate-only`, `--replace`) |
| [render_kn5_views.py](../../scripts/render_kn5_views.py) | Blender | viste dal posto guida ricostruite **dalla geometria letta nel KN5** (vedi [cap. 10](10-verifica-e-qualita.md)) |
| [render_sample_section.py](../../scripts/render_sample_section.py), [render_horizon_check.py](../../scripts/render_horizon_check.py), [scan_sky_holes.py](../../scripts/scan_sky_holes.py) | Blender | anteprime del tratto campione, controllo dell'orizzonte, ricerca di "buchi" verso il cielo |
| [bake_vegetation_impostors.py](../../scripts/bake_vegetation_impostors.py) | Blender | impostor PNG dai modelli Poly Haven (servono gli originali, non inclusi) |
| [prepare_surface_textures.py](../../scripts/prepare_surface_textures.py) | Blender | texture grandi di asfalto, prato, banchina, muro a secco |
| [make_roadside_textures.py](../../scripts/make_roadside_textures.py) | Blender | texture originali di recinzioni e arredo |
| [finalize_real_road.py](../../scripts/finalize_real_road.py) | Python | mette un render come `ui/preview.png` nella build e aggiorna il manifest |
| [make_release.py](../../scripts/make_release.py) | Python | crea `release/<slug>.zip`, `release/blender/<slug>.blend.zip` e `SHA256SUMS.txt`, senza modificare la build |
| [update_golden.py](../../scripts/update_golden.py) | Python | rigenera i file golden del demo (solo per cambi di formato voluti) |
| [windows_scene_setup.py](../../scripts/windows_scene_setup.py) | Blender | configura la scena demo per l'ambiente Windows locale |

## 3.10 Test

- `tests/unit/`: primitive binarie, writer con byte attesi scritti a mano, reader,
  coordinate, geometria, validazione, configurazione, installazione, geodati, segnaletica.
- `tests/integration/`: pacchetto demo completo, pipeline OSM, golden, test Blender headless
  (saltato se Blender non c'è: è l'unico test "skipped" nell'esito 212 passati, 1 saltato).
- `tests/blender/run_blender_tests.py`: in Blender verifica che la raccolta non modifichi la
  scena, che posizioni, triangoli, materiali e **UV** coincidano con il percorso Python puro,
  e che gli operatori dell'add-on funzionino.

Dettagli, comandi e controlli in gioco: [cap. 10](10-verifica-e-qualita.md).

## 3.11 Documenti tecnici da prendere con cautela

Alcuni documenti in `docs/` sono stati scritti il 1° dicembre 2026, prima della build reale, e
in parte sono superati. Il codice fa fede:

- [docs/architecture.md](../architecture.md) descrive bene writer, modello e pipeline, ma non
  la build del tracciato reale né gli adapter di scenografia; dice che solo `addon/` importa
  `bpy`, mentre anche gli script lo fanno (com'è naturale).
- [docs/decisions/README.md](../decisions/README.md) non elenca gli ADR 0013–0015.
- [ADR 0009](../decisions/0009-blender-versions.md) e [docs/testing-strategy.md](../testing-strategy.md)
  danno come provato solo Blender 5.2.2 su Linux; la build del tracciato usa Blender 4.5.9 LTS
  su Windows.
- [docs/track-folder-structure.md](../track-folder-structure.md) considera
  `extension/ext_config.ini` "fuori ambito": la build lo scrive.
- [docs/kn5-format.md](../kn5-format.md) e [docs/coordinate-conversion.md](../coordinate-conversion.md)
  dicono che nessun KN5 è stato provato in gioco e che l'orientamento degli helper è
  un'ipotesi: il tracciato è stato guidato in VR e la build corregge l'orientamento della
  partenza (vedi [cap. 9](09-formato-kn5-e-pacchetto-ac.md#97-conversione-delle-coordinate)).
