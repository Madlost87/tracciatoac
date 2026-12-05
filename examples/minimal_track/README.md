# Esempio: circuito minimo (ACTX Demo Ring)

Circuito originale generato interamente dal codice (`src/ac_track_exporter/demo.py`):
anello di 60 m di raggio, carreggiata di 10 m, erba, muro interno ed esterno, texture
procedurali 64×64. Nessun asset di terzi.

| Oggetto Blender | Tipo | Ruolo |
|---|---|---|
| `1ROAD_main` | mesh | strada (ROAD) |
| `1GRASS_ground` | mesh | terreno (GRASS), 200×200 m, 5 cm sotto la strada |
| `1WALL_outer`, `2WALL_inner` | mesh | muri (WALL), alti 1,5 m |
| `AC_START_0` | empty | partenza, 10 m prima del traguardo |
| `AC_PIT_0` | empty | box (sulla strada, l'MVP non ha una pit lane) |
| `AC_HOTLAP_START_0` | empty | partenza hotlap |
| `AC_TIME_0_L`, `AC_TIME_0_R` | empty | traguardo: sinistra (interno) e destra (esterno) |

Senso di marcia: antiorario visto dall'alto. Convenzione degli helper (da verificare in gioco):
+Y locale dell'empty = senso di marcia.

## Percorso A: senza Blender

```bash
ac-track-exporter demo build/            # oppure: PYTHONPATH=src python -m ac_track_exporter.cli demo build/
ac-track-exporter inspect build/actx_demo_ring/actx_demo_ring.kn5
```

## Percorso B: con Blender (stessa geometria)

```bash
# 1. crea la scena .blend
blender --background --factory-startup --python scripts/build_scene_blend.py -- --save build/demo.blend
# 2. esporta in modalità headless con la configurazione di questo esempio
blender --background build/demo.blend --python-exit-code 2 --python scripts/blender_export.py -- \
    --config examples/minimal_track/ac_track.json --out build/from_blender --replace
```

Oppure si apre `build/demo.blend` e si usa il pannello **View3D › Sidebar (N) › AC Track**
(add-on installato, vedi README principale).

## Installazione e test in gioco

Seguire [docs/testing-strategy.md](../../docs/testing-strategy.md) §6. L'installazione è sempre
dry-run, a meno di passare `--apply`.
