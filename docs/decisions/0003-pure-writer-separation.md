# 0003 — Separazione tra codice dipendente da bpy e writer KN5 puro

Stato: accettato · Data: 2026-12-01

## Contesto
Gli exporter esistenti (moppius, KinG) mescolano lettura della scena, conversione e serializzazione
in classi che importano `bpy`: si possono testare solo dentro Blender.

## Opzioni
1. Tutto nell'add-on.
2. Writer puro + adapter Blender sottile che produce un modello intermedio.

## Decisione
Opzione 2. Solo `ac_track_exporter/addon/` importa `bpy`/`bmesh`. Anche la conversione delle
coordinate e il baking delle mesh (`core/coords.py`, `core/geometry.py`) sono puri: l'adapter estrae
dati grezzi in spazio Blender (`MeshSource`).

## Motivazione
- Test veloci con pytest senza Blender (oltre 100 test in < 1 s).
- La stessa pipeline serve add-on, script headless e CLI.
- Il modello intermedio è il contratto stabile tra le parti.

## Conseguenze
- Il pacchetto non ha dipendenze runtime (gira nel Python di Blender).
- Il percorso Python puro (`demo.py`) e quello Blender vengono confrontati nel test Blender.
- Python puro è più lento di numpy sulle mesh grandi (rischio T9).

## Questioni aperte
- Introdurre numpy opzionale nell'adapter senza renderlo obbligatorio nel core.
