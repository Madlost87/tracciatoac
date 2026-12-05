# 0011 — OpenStreetMap come sorgente della planimetria delle strade reali

Stato: accettato · Data: 2026-12-01

## Contesto
L'utente vuole replicare un tratto reale di 4–5 km, rispettando tracciato e quote. Servono una
planimetria affidabile, ottenibile senza strumenti proprietari, e un modo controllabile di scegliere il tratto.

## Opzioni
1. Disegno manuale in Blender sopra un'immagine.
2. Traccia GPS (GPX) registrata dall'utente.
3. OpenStreetMap: way selezionate per id.
4. Selezione automatica (percorso più breve tra due punti nel grafo stradale).

## Decisione
Opzione 3 come primo canale; GPX in roadmap. Le way si indicano **per id**, eventualmente tagliate con un nodo
di inizio e uno di fine. Il lavoro avviene **offline** su file locali (XML OSM o JSON Overpass);
il download è un comando separato ed esplicito (`osm-fetch`) che invia solo gli id, con User-Agent generico.
Nessun test usa la rete.

## Motivazione
- OSM è libero (ODbL), copre ovunque ed è preciso abbastanza (1–3 m) per partire.
- La selezione per id è deterministica e verificabile. Il routing automatico (opzione 4) potrebbe scegliere
  una strada diversa senza che l'utente se ne accorga.
- Lavorare offline rende i test riproducibili e non invia dati di posizione senza un'azione esplicita.

## Conseguenze
- Obblighi ODbL: attribuzione automatica in `ui_track.json`; il file centerline è un database derivato.
- I file con coordinate reali sono esclusi da git (`*.osm*`, `*.centerline.json`, `*.gpx`).
- Concatenazione delle way rigorosa: diramazioni, interruzioni e way chiuse dentro una catena sono errori.

## Questioni aperte
- Larghezza variabile lungo il percorso (oggi costante).
- Import GPX come alternativa o correzione dell'asse.
- Cronometraggio dei percorsi punto-punto (helper dedicati non verificati).
