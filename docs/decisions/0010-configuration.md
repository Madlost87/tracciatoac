# 0010 — Configurazione: proprietà Blender, JSON o entrambe

Stato: accettato · Data: 2026-12-01

## Contesto
Servono metadati del circuito, superfici personalizzate e override dei materiali. Le proprietà Blender
sono comode nella UI ma vivono nel `.blend` (binario, poco adatto a git, può contenere percorsi personali).
Un JSON è versionabile e funziona headless. moppius usa `settings.json` accanto all'output.

## Opzioni
1. Solo proprietà Blender. 2. Solo JSON. 3. Entrambi, con precedenza definita.

## Decisione
Opzione 3. Canonico: `ac_track.json` (schema v1, `core/config.py`), con le sezioni `track`, `surfaces`
e `materials`; le chiavi sconosciute sono rifiutate. Le proprietà `Scene.ac_track` coprono i campi base
e i percorsi. Precedenza: argomenti CLI > JSON > proprietà Blender > default.

## Motivazione
Riproducibilità (JSON in git), uso headless e comodità nella UI. Rifiutare le chiavi sconosciute evita refusi silenziosi.

## Conseguenze
- I percorsi personali (content/tracks) non vanno nel JSON condiviso: usare `*.local.json`
  (ignorato da git) o la CLI.
- Due fonti di verità per i campi base: il pannello disattiva i campi quando è impostato un JSON.

## Questioni aperte
- Override per nodo (flag delle mesh) con wildcard come in moppius `settings.json`.
- Migrazione automatica dello schema quando arriverà la v2.
