# Requisiti

Legenda stato: ✅ implementato e testato (fuori dal gioco) · 🟡 parziale · ⬜ non iniziato · 🎮 richiede verifica in gioco.

## Ambito

- Assetto Corsa per PC (non ACC); circuiti e strade, non auto.
- Windows come piattaforma utente principale. Lo sviluppo e i test automatici girano anche su Linux.
- Blender 4.2 LTS o successivo (verificato su 5.2.2 LTS, vedi [ADR 0009](decisions/0009-blender-versions.md)).
- Nessun contenuto proprietario Kunos nel repository.

## Requisiti funzionali

| ID | Requisito | Stato |
|---|---|---|
| R-UI-1 | Operatori `Validate Track`, `Export KN5`, `Install/Test in Assetto Corsa` in un pannello Blender | ✅ (operatori e pannello; nessun avvio del gioco) |
| R-CLI-1 | Export headless: `blender --background file.blend --python scripts/blender_export.py -- …` | ✅ |
| R-CLI-2 | CLI senza Blender per ispezionare KN5 e costruire/installare pacchetti | ✅ |
| R-GEO-1 | Lettura di mesh valutate (modificatori applicati), trasformazioni, materiali, UV, immagini | ✅ |
| R-GEO-2 | Scala metrica: 1 BU = 1 m; avvisi se il sistema di unità non è metrico o la scala ≠ 1 | ✅ |
| R-GEO-3 | Conversione degli assi Blender → AC ([coordinate-conversion.md](coordinate-conversion.md)) | ✅ 🎮 |
| R-GEO-4 | Triangolazione su copia temporanea, senza modificare la scena | ✅ (verificato dal test Blender) |
| R-GEO-5 | Normali (corner normals di Blender) e tangenti (MikkTSpace di Blender) | ✅ 🎮 |
| R-GEO-6 | Più materiali per oggetto → nodi `_SUB<n>` | ✅ |
| R-GEO-7 | Suddivisione delle mesh oltre 65 536 vertici | ✅ |
| R-GEO-8 | Scala negativa gestita (inversione del winding) | ✅ |
| R-TEX-1 | Incorporamento di texture PNG/DDS già esistenti come file o immagini packed | ✅ (PNG testato; DDS solo come passthrough) |
| R-TEX-2 | Conversione automatica in DDS con mipmap | ⬜ ([ADR 0005](decisions/0005-textures-and-dds.md)) |
| R-KN5-1 | Scrittura di KN5 v5 deterministica | ✅ 🎮 |
| R-KN5-2 | Valutazione della v6 | 🟡 (il reader legge v6; scrittura non prevista finché il campo `extra` è ignoto) |
| R-KN5-3 | Albero di nodi valido: radice dummy, mesh, dummy helper | ✅ |
| R-AC-1 | Riconoscimento di `1ROAD_*`, `1GRASS_*`, `1KERB_*`, `1SAND_*`, `1PIT_*`, `1WALL_*` e chiavi personalizzate | ✅ |
| R-AC-2 | Validazione di `AC_START_n`, `AC_PIT_n`, `AC_HOTLAP_START_n`, `AC_TIME_n_L/R`, `AC_OPEN_*`, `AC_AUDIO_*`, `AC_CREW_n` | ✅ |
| R-TRK-1 | `data/surfaces.ini` generato dalle chiavi usate | ✅ 🎮 |
| R-TRK-2 | `ui/ui_track.json` | ✅ 🎮 |
| R-TRK-3 | `models.ini` / `models_<layout>.ini` solo quando necessario (più KN5 o layout) | ⬜ (non necessario per l'MVP a layout singolo) |
| R-TRK-4 | `map.png`, `ui/outline.png`, `ui/preview.png`, marcati come placeholder | ✅ (`map.ini` non generato, vedi rischi) |
| R-LOG-1 | Log leggibili; distinzione tra errore, avviso e suggerimento | ✅ |
| R-LOG-2 | Interruzione dell'export in presenza di errori, senza file parziali | ✅ |
| R-CFG-1 | Configurazione via proprietà Blender e `ac_track.json` ([ADR 0010](decisions/0010-configuration.md)) | ✅ |
| R-OSM-1 | Lettura di file OSM (XML) e Overpass (JSON) offline | ✅ |
| R-OSM-2 | Selezione del tratto per id delle way + nodi di inizio e fine; errore su diramazioni e interruzioni | ✅ |
| R-OSM-3 | Proiezione in metri locali con precisione < 1 mm (TM, k0 = 1) | ✅ |
| R-OSM-4 | Linea centrale uniforme, levigatura opzionale con scostamento riportato | ✅ |
| R-OSM-5 | Generazione della strada (carreggiata, banchine, barriere, helper) senza Blender e in Blender | ✅ 🎮 |
| R-OSM-6 | Attribuzione ODbL automatica in `ui_track.json` | ✅ |
| R-OSM-7 | Quote da DTM (heightmap) lungo l'asse e terreno circostante | ⬜ (prossimo passo) |
| R-OSM-8 | Download esplicito via Overpass, con solo gli id inviati e User-Agent generico | ✅ (testato con un server finto; nessuna chiamata reale eseguita) |
| R-AI-1 | Linea AI: solo documentazione, fuori dall'MVP ([track-folder-structure.md](track-folder-structure.md) §ai) | ✅ (doc) |

## R-INST — Installazione

| ID | Regola | Stato |
|---|---|---|
| R-INST-1 | La destinazione deve essere una directory esistente `…/content/tracks` | ✅ |
| R-INST-2 | Rifiuto di destinazioni sospette (vicine alla radice, non `content/tracks`) | ✅ |
| R-INST-3 | Slug controllato `^[a-z0-9][a-z0-9_]{0,62}$` | ✅ |
| R-INST-4 | Mai sovrascrivere un circuito non creato da questo strumento (manifest assente) | ✅ |
| R-INST-5 | Conferma esplicita (`--overwrite` / checkbox) per sostituire una nostra installazione precedente | ✅ |
| R-INST-6 | `--dry-run` di default: la CLI richiede `--apply`, il dialog Blender ha "Dry run" attivo | ✅ |
| R-INST-7 | Backup della versione precedente **fuori** da `content/tracks` | ✅ |
| R-INST-8 | Nessun percorso assoluto personale nel repository (`.gitignore`, `*.local.json`) | ✅ |
| R-INST-9 | Avvio di AC o Content Manager | ⬜ (manuale nell'MVP) |

## Requisiti non funzionali

- Writer KN5 in Python puro, senza `bpy` ([ADR 0003](decisions/0003-pure-writer-separation.md)).
- Nessuna dipendenza runtime esterna.
- Type hints ovunque; mypy `--strict` sul codice non-Blender.
- Nessun `try/except` generico.
- Output deterministico, coperto da test golden.
- Non dichiarare compatibilità col gioco senza un test registrato in [testing-strategy.md](testing-strategy.md).

## MVP

Scena: un circuito chiuso semplice con una mesh stradale, una di terreno e alcune
barriere. Un materiale per oggetto e texture semplici generate dal progetto. Nessuna mesh skinned,
animazione, cifratura o asset proprietario. Una posizione di partenza, un box e un gate
di cronometraggio. KN5 v5, `surfaces.ini`, `ui_track.json`; installazione manuale accettabile.

Realizzazione: `ac_track_exporter.demo` (anello di 60 m di raggio, 377 m)
e `scripts/build_scene_blend.py`, che genera la stessa scena in Blender.

### Criteri di accettazione

| # | Criterio | Stato al 2026-12-01 |
|---|---|---|
| 1 | Una scena minima nostra viene esportata | ✅ (pipeline pura e Blender 5.2.2) |
| 2 | Il KN5 viene riletto dal parser diagnostico | ✅ |
| 3 | La cartella del circuito viene generata correttamente | ✅ (struttura; correttezza per il gioco 🎮) |
| 4 | AC mostra il circuito nel menu o in Content Manager | 🎮 pendente |
| 5 | Una sessione Practice si avvia | 🎮 pendente |
| 6 | L'auto appare nella posizione prevista | 🎮 pendente (orientamento H-ORIENT da verificare) |
| 7 | La strada ha collisione e grip | 🎮 pendente |
| 8 | Muri e terreno si comportano correttamente | 🎮 pendente |
| 9 | Nessun file proprietario usato | ✅ (texture e geometria generate dal codice) |
| 10 | Test ripetibile seguendo la documentazione | 🟡 (procedura scritta in [testing-strategy.md](testing-strategy.md) §6, non ancora eseguita) |

**L'MVP non è completato** finché i criteri 4–8 non sono verificati in gioco.
Nessuna estensione dell'MVP prima di allora.
