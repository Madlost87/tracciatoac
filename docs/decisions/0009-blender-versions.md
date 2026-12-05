# 0009 — Gestione delle versioni di Blender

Stato: accettato · Data: 2026-12-01

## Contesto
La richiesta indica Blender 4.x o la versione stabile installata. Sulla macchina di sviluppo è installato
**Blender 5.2.2 LTS**. Dalla 4.1 `Mesh.corner_normals` sostituisce `calc_normals_split` e l'auto smooth;
dalla 4.2 esiste il sistema "extensions" (`blender_manifest.toml`) accanto agli add-on legacy (`bl_info`).

## Opzioni
1. Supportare 3.x–5.x con rami di compatibilità.
2. Minimo 4.2 LTS, API moderne, test sulla versione installata.

## Decisione
Opzione 2: `blender_version_min = 4.2.0`. Il pacchetto espone sia `bl_info` + `register()`
(installazione legacy) sia `blender_manifest.toml` (extension).

## Motivazione
Le API di normali e tangenti cambiano proprio tra 4.0 e 4.1; supportare versioni precedenti
raddoppierebbe l'adapter senza beneficio per un progetto nuovo.

## Conseguenze
- Verificato: 5.2.2 LTS (headless, Linux). Da verificare: 4.2 LTS, 4.5 LTS, Windows.
- `Material.use_nodes` è deprecato nella 5.x (DeprecationWarning verificato su 5.2.2): `build_scene_blend.py` lo imposta solo su versioni < 5.0.

## Questioni aperte
- CI con più versioni di Blender (download ufficiali da blender.org, mai mirror non affidabili).
