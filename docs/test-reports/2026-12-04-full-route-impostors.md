# Percorso completo: vegetazione impostor, asfalto, orizzonte, grip, collisioni

Data: 4 dicembre 2026. Windows, Blender 4.5.9 LTS. Build `build/mizzole-castagne/campione/`,
installata in AC con backup in `ac_backups/actx_mizzole_castagne-20261204-164122`
(8 file verificati con SHA-256). Nessuna prova in gioco fatta da me.

## Esiti offline

- 201 test passati (1 saltato: Blender non trovato dal test headless), mypy pulito; ruff:
  solo l'avviso preesistente B007 in `track/vine_texture.py`.
- Esportazione: 0 errori, 5 avvisi (divisione automatica di mesh oltre 65.536 vertici).
- Triangoli totali 344.594, contro 472.449 della build precedente.
- Vegetazione: 453 alberi a sfera sostituiti da alberi a X, 92 ulivi, 716 cespugli,
  fasce boscate con 1.250 alberi e 932 arbusti, 5.638 tratti di erba alta in banchina,
  1.010 piante spontanee; prato su 48.670 facce di terreno.
- Orizzonte: 5 anelli, 2.027 triangoli, ampiezza totale ~13,6 km. Le viste con cielo
  magenta (`orizzonte2-*.png`) non mostrano più cielo sotto la linea delle colline.
- Collisioni: 322 stazioni di parete e 434 paletti per i tronchi, 8.460 triangoli in un
  nodo `1WALL_proxy` non renderizzato.
- `surfaces.ini`: ROAD 0.98/0, VERGE 0.88/0, GRASS 0.74/0.
- Anteprime Cycles: `campione-v2-*.png` per il tratto campione e
  `campione-full-<campione>.png` per il resto del percorso.

## Da verificare in gioco

- Sensazione di guida sull'erba e sulla banchina; contatto con le pareti invisibili.
- Mipmap e alpha-to-coverage delle sagome a X da lontano; FPS.
- Il cielo e la nebbia di CSP sugli anelli lontani: oltre il DTM regionale il profilo
  delle colline è approssimato (Lessini a nord, pianura a sud), non rilevato.
- Guardrail a 5,7–6,1 km visti in Street View ma non ancora modellati.
