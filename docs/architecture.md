# Architettura

```text
             Blender (bpy)                              Python puro (testabile senza Blender)
┌──────────────────────────────────┐      ┌──────────────────────────────────────────────────────────┐
│ addon/                           │      │ core/          model, coords, geometry, diagnostics,     │
│  blender_adapter.py  ── legge ──►│ ───► │                config (ac_track.json)                    │
│  operators.py  (Validate/Export/ │      │ validation/    rules.py ─► Report (error/warning/hint)   │
│                 Install)         │      │ kn5/           binary, writer, reader (diagnostico)      │
│  panels.py, properties.py        │      │ track/         surfaces, ui, images, package, install    │
└──────────────────────────────────┘      │ pipeline.py    validate → abort → package → self-check   │
 scripts/blender_export.py (headless)     │ cli.py         inspect / demo / install / osm-* / road   │
                                          │ scenespec.py   scena procedurale (demo, strade)          │
                                          │ geo/           osm, route, projection, centerline,       │
                                          │                road_builder (strade reali da OSM)        │
                                          │ demo.py        circuito procedurale originale            │
                                          └──────────────────────────────────────────────────────────┘
```

## Moduli e responsabilità

### 1. Blender adapter — `addon/`
Unico codice che importa `bpy`, `bmesh`.
- `blender_adapter.py`: legge la scena e produce un `Kn5Document`. Non scrive mai
  sugli oggetti dell'utente: la mesh valutata viene copiata con
  `bpy.data.meshes.new_from_object`, triangolata con bmesh **sulla copia** e rimossa
  in `finally` (verificato dal test Blender "scene unchanged").
  Emette nello stesso `Report` i controlli che solo Blender può fare (unità, tipo di oggetto,
  sorgente delle immagini).
- `operators.py`: tre operatori `ac_track.validate`, `ac_track.export`, `ac_track.install`.
  Sono wrapper sottili sulla pipeline.
- `panels.py`, `properties.py`: pannello nella sidebar "AC Track" e proprietà della scena.
- `scripts/blender_export.py`: stessa pipeline, eseguita in modalità headless.

### 2. Modello intermedio — `core/model.py`
Dataclass senza dipendenze: `Kn5Document`, `Texture`, `Material`, `ShaderProperty`,
`TextureMapping`, `DummyNode`, `MeshNode`, `Vertex`, `Kn5Matrix` (16 float in ordine KN5),
`TrackMetadata`. Le coordinate nel modello sono **già in spazio AC**. Gli indici sono
liste di interi (triangoli). `core/geometry.py` definisce `MeshSource`/`Corner`, l'ingresso
dei dati ancora in spazio Blender, e `bake_mesh` (conversione, deduplicazione,
suddivisione per materiale e per limite di vertici, bounding sphere).

### 3. KN5 writer — `kn5/`
- `binary.py`: primitive little-endian con validazione (intervalli, NaN, lunghezza delle stringhe).
- `writer.py`: `write_kn5(doc) -> bytes`, deterministico. Controlla la coerenza
  (indici, materiali, texture referenziate, duplicati) prima di scrivere.
  `write_kn5_file` scrive in modo atomico (file temporaneo + `os.replace`).
- `reader.py`: parser diagnostico indipendente (v5/v6, skinned in sola lettura).
  Rifiuta i file cifrati CSP.
- `presets.py`: materiale `ksPerPixel` conservativo.

### 4. Track package builder — `track/`
- `surfaces.py`: parsing dei nomi fisici (`1ROAD_x` → `ROAD`) e `surfaces.ini`.
- `ui.py`: `ui_track.json`.
- `images.py`: encoder PNG minimale e rasterizzazione dall'alto per `map.png` e `outline.png`.
  Ogni PNG generato porta un marcatore "placeholder".
- `package.py`: scrive `<out>/<slug>/` con un manifest (`ac_track_exporter.json`,
  hash sha256 dei file). Non sovrascrive cartelle prive del manifest.
- `install.py`: installazione sicura in `content/tracks` (vedi [requirements](requirements.md) §R-INST).

### 5. Validator — `validation/rules.py`
Opera su `Kn5Document` e `TrackMetadata`. Codici e motivazioni in
[validation-rules.md](validation-rules.md).

## Flusso

1. **Validate Track**: adapter → `validate_document` → report (nessuna scrittura).
2. **Export KN5**: adapter → validazione → **stop se ci sono errori** → `write_package` →
   rilettura del KN5 con il reader (self-check sui conteggi).
3. **Install/Test**: `plan_install` (dry-run di default, mostra il piano) →
   conferma esplicita → `execute_install` (staging nascosto, backup fuori da
   `content/tracks`, ripristino in caso di errore). L'avvio del gioco resta manuale
   nell'MVP ([roadmap](roadmap.md)).

## Gerarchia

L'MVP esporta una radice dummy (nome = slug) con figli diretti:
nodi mesh in spazio mondo AC e dummy `AC_*` con matrice mondo. Empty non `AC_*`
e relazioni di parentela vengono ignorati, perché le trasformazioni sono già incorporate.
Motivazione in [coordinate-conversion.md](coordinate-conversion.md) §6.

## Errori

- Nessun `except Exception` generico (regola `BLE` di ruff attiva). Le eccezioni attese sono
  tipizzate: `Kn5WriteError`, `BinaryValueError`, `Kn5ReadError`, `ConfigError`,
  `InstallError`, `ExportAborted` (contiene il `Report`).
- I problemi della scena diventano `Issue` nel `Report`. Le eccezioni indicano bug
  o condizioni impossibili da proseguire.

## Dipendenze

Runtime: **nessuna** oltre la libreria standard, perché lo stesso codice gira nel Python di Blender.
Sviluppo: pytest, ruff, mypy. Python ≥ 3.10.

## Installazione dell'addon

Il pacchetto `ac_track_exporter` è contemporaneamente:
- un pacchetto Python (`pip install -e .`) importabile senza Blender;
- un add-on Blender: `bl_info` e `register()` in `__init__.py`, che importano `addon/` solo
  quando Blender li invoca, più `blender_manifest.toml` per le estensioni 4.2+.
  Vedi [ADR 0009](decisions/0009-blender-versions.md).

## Strade reali — `geo/`

Python puro; rete solo in `osm.fetch_overpass`. Dettagli in [osm-import.md](osm-import.md).

```text
osm.load_osm ─► route.build_route ─► centerline.centerline_from_route ─► road_builder.road_scene ─► SceneSpec
 (XML/JSON)      (concatena le way,   (proiezione TM locale, spline,       (carreggiata, banchine,     │
                  taglia, larghezza)   ricampionamento, levigatura)          barriere, helper)          ▼
                                                                    scenespec.scene_document ─► pipeline
                                                                    scripts/build_scene_blend.py ─► .blend
```
