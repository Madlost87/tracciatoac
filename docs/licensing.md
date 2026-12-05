# Licenze e aspetti legali

> Nota: questo documento descrive le scelte del progetto, **non** è una consulenza legale.

## Licenza del progetto

**GPL-3.0-or-later** ([ADR 0004](decisions/0004-project-license.md)). Testo completo in `LICENSE`.

## Codice di terzi

| Fonte | Licenza | Uso consentito | Uso attuale |
|---|---|---|---|
| moppius / I-Rinka | GPL-3.0(-or-later) | copia o adattamento compatibile con GPL-3.0-or-later, mantenendo copyright e note | nessuna copia; solo studio |
| semiloker | MIT | copia con avviso di copyright e licenza | nessuna copia |
| KinG-InFeT | Apache-2.0 | compatibile con GPLv3 (non con GPLv2); copia con NOTICE e indicazione delle modifiche | nessuna copia |
| gro-ove/actools | Ms-PL | **non** compatibile con GPL per il codice copiato | solo studio del layout; nessuna copia |
| RaduMC/kn5-converter | nessuna (tutti i diritti riservati) | nessuno | escluso |
| leBluem, ksEditorAt | nessuna / derivato proprietario | nessuno | esclusi; non scaricati |

Regola: prima di copiare anche poche righe da una fonte, aggiungere una voce qui e in
`CONTRIBUTING.md` con la licenza verificata e il commit, e mantenere l'avviso di copyright.

Conoscere un formato di file leggendo il codice altrui non equivale a copiare il codice.
Il nostro writer e reader sono scritti da zero e la loro struttura è diversa da tutte le fonti.

## Contenuti Kunos e di terzi

- Nessun file del gioco (KN5, texture, `surfaces.ini` di sistema, SDK, esempi) nel repository.
  `.gitignore` blocca `*.kn5`, `*.dds`, `*.fbx`, `*.ai`, `*.acd`, tranne `tests/golden/*.kn5`,
  generati dal progetto.
- I golden e la scena demo contengono solo geometria e texture **generate dal codice**.
- Nessun circuito o texture di terzi senza permesso esplicito, documentato in questo file.

## Cifratura e protezioni

- Il reader rifiuta i file con il marker di cifratura CSP (`__AC_SHADERS_PATCH_KN5ENC_v1__`).
- Il progetto **non** decifra KN5 protetti, non aggira protezioni di mod commerciali e non
  scrive KN5 cifrati.
- `inspect` è pensato per file propri o creati dal progetto.

## Marchi

"Assetto Corsa" e "Kunos" sono marchi dei rispettivi titolari. Il progetto non è affiliato
né approvato da Kunos Simulazioni o 505 Games.

## Add-on Blender

Il codice che importa `bpy` gira all'interno di Blender (GPL). La scelta di GPL-3.0-or-later
elimina il dubbio di compatibilità ed è richiesta dalla piattaforma
extensions.blender.org per gli add-on pubblicati.

## OSM — Dati OpenStreetMap

- Licenza: **Open Database License (ODbL) 1.0**, © OpenStreetMap contributors
  (https://www.openstreetmap.org/copyright).
- Un circuito generato (KN5, cartella del circuito) è un *Produced Work*: chi lo pubblica deve
  **attribuire** OSM. `road_metadata` scrive l'attribuzione nella `description` di `ui_track.json`;
  va ripetuta nella pagina del mod.
- Un file `.centerline.json` derivato da OSM è un *Derivative Database*: se viene pubblicato, va
  rilasciato con ODbL.
- Il repository **non** contiene dati OSM reali. `tests/fixtures/synthetic_road.osm` è inventato.
  `.gitignore` esclude `*.osm`, `*.osm.json`, `*.osm.pbf`, `*.gpx`, `*.centerline.json`.
- Overpass API: si usa solo su comando esplicito (`osm-fetch`), con User-Agent generico e una richiesta
  per esecuzione, nel rispetto delle regole d'uso del servizio (niente scraping massivo).
- DTM e ortofoto (passi futuri): usare solo fonti con licenza aperta compatibile (es. CC BY 4.0, IODL 2.0)
  e registrarle qui prima dell'uso.
