# 0015 — Grip fuori strada e collisioni

Stato: accettato per il prototipo · Data: 2026-12-04

## Problema

Uscendo dall'asfalto l'auto diventava ingestibile: l'erba aveva `FRICTION=0.6` e
soprattutto `DAMPING=0.1`, cioè la resistenza all'avanzamento della sabbia.
Nessun oggetto aveva collisione: guardrail, muri e case si attraversavano.

## Confronto con le piste installate (letto dai loro `data/surfaces.ini`)

| Pista | Superficie | Friction | Damping |
|---|---|---|---|
| AC, valori di sistema | GRASS / SAND | 0.60 / 0.80 | 0 / 0.10 |
| Fuji | GRASS / RUNOFF | 0.70 / 0.87 | 0 / 0 |
| Black Cat County (strade di campagna) | OFF / CUT / OLD | 0.70 / 0.80 / 0.91 | 0 |
| Nordschleife | OUT (banchina) | 0.90 | 0.01 |
| Laguna Seca | GRAVEL / SAND | 0.75 / 0.80 | 0.04 / 0.15 |

Il damping si usa solo per ghiaia e sabbia. Sull'erba Kunos non lo usa mai.

## Decisione

- `ROAD` 0.98.
- `VERGE` (nuova, mesh `1VERGE_L` / `2VERGE_R`, banchina di 0,6 m): 0.88, damping 0,
  valida per il giro.
- `GRASS` (terreno): 0.74, damping 0. Sta fra l'"OFF" e il "CUT" di Black Cat County.

Il passaggio asfalto → banchina → prato è graduale: 0.98 → 0.88 → 0.74.

## Collisioni

Le mesh visive restano senza fisica. Si aggiunge un'unica mesh invisibile
`1WALL_proxy` (nodo KN5 `renderable` off, senza ombre), circa 8.000 triangoli:

- pareti verticali, a stazioni di 2 m, sul lato rivolto alla strada di guardrail,
  parapetti, muri in sasso e intonacati, muri OSM, facciate e transenne dell'evento;
  solo entro 9 m dal bordo carreggiata;
- paletti ottagonali (raggio 0,3 m, alti 3 m) per tronchi, pali e pilastri entro
  7 m dal bordo; niente collisione per alberelli sotto 2,5 m, cespugli, erba e vigneti;
- nulla oltre queste distanze: chiome e alberi lontani non hanno collisione.

## Limiti

Valori iniziali da provare in gioco. Le pareti seguono il punto più vicino di ogni
oggetto ogni 2 m: approssimano la forma, non la ricalcano.
