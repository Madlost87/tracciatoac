# 0006 — Triangolazione

Stato: accettato · Data: 2026-12-01

## Contesto
KN5 memorizza liste di triangoli. Le scene Blender contengono quad e n-gon e i modificatori non sono applicati.
Non si deve mai modificare la scena dell'utente.

## Opzioni
1. Modificatore Triangulate temporaneo sull'oggetto (modifica la scena, anche se temporaneamente).
2. `mesh.loop_triangles` sulla mesh valutata, senza bmesh.
3. Copia valutata (`new_from_object`) + `bmesh.ops.triangulate` sulla copia + rimozione.

## Decisione
Opzione 3, con `quad_method="BEAUTY"` e `ngon_method="BEAUTY"`.

## Motivazione
- Non distruttiva: il test Blender confronta l'impronta della scena prima e dopo.
- `calc_tangents` (MikkTSpace) richiede facce con al massimo 4 lati: triangolando prima, funziona con gli n-gon.
- Normali e tangenti vengono calcolate sulla stessa triangolazione che viene esportata.

## Conseguenze
- Costo di memoria: una copia per oggetto alla volta.
- La triangolazione "beauty" può differire da quella di Blender nel viewport per i quad non planari (accettato).

## Questioni aperte
- Rispetto delle normali personalizzate (custom split normals) dopo bmesh: da verificare con un caso di test.
