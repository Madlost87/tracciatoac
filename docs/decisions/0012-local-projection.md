# 0012 — Proiezione locale per coordinate geografiche

Stato: accettato · Data: 2026-12-01

## Contesto
I dati OSM sono latitudine e longitudine WGS84. Il KN5 usa metri in float32. Con coordinate UTM
(~5 000 000 m) un float32 ha una risoluzione di ~0,5 m: inaccettabile per una strada.
In futuro servirà anche convertire le coordinate verso i DTM, pubblicati di solito in UTM/ETRS89.

## Opzioni
1. UTM standard + traslazione dell'origine.
2. Equirettangolare locale (x = R·Δλ·cos φ0, y = R·Δφ).
3. Transverse Mercator con meridiano centrale e origine nel centro del percorso, k0 = 1.

## Decisione
Opzione 3: serie di Krüger al 6° ordine (Karney 2011), implementata in Python puro (`geo/projection.py`).
Assi: x est, y nord (Blender X e Y). Le stesse funzioni forniscono UTM (k0 = 0,9996) per i DTM.

## Motivazione
- Coordinate piccole (±5 km), quindi precisione float32 sub-millimetrica.
- Fattore di scala ≈ 1 (errore < 1e-6 entro ~10 km dal meridiano): le distanze in gioco coincidono con quelle reali.
- L'equirettangolare (opzione 2) ha errori di scala in direzione N-S che crescono con l'estensione; Krüger
  costa poco ed è esatto al millimetro.
- Nessuna dipendenza (pyproj non è disponibile nel Python di Blender).

## Conseguenze
- Il nord di griglia differisce dal nord geografico di una piccola convergenza (≈ 4e-5 rad a 300 m dal
  meridiano centrale nel test): irrilevante.
- WGS84 ed ETRS89 differiscono di meno di 1 m in Europa: ignorato, documentato.
- Test: valori di riferimento (arco di meridiano, UTM 32N) e round trip < 1 mm.

## Questioni aperte
- Datum dei DTM regionali (ETRS89/RDN2008, Monte Mario/Gauss-Boaga per dati vecchi): servirà una
  trasformazione per Gauss-Boaga se l'utente avrà solo dati in quel sistema.
