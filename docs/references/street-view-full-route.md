# Street View, tutto il percorso (500–7.370 m)

Rilievo del 4 dicembre 2026. Immagini Google Street View di aprile 2026 (2900 m: foto
utente, febbraio 2023; 4900 m: luglio 2024), guardate nella direzione di marcia.
Le stazioni sono metri planimetrici dalla partenza. Il tratto 0–500 m è descritto in
`sample-section-0-500.md`.

| m | Strada | Asfalto e segnaletica | Ai lati |
|---|---|---|---|
| 900 | SP35 | grigio chiaro, mezzeria doppia continua, bordi bianchi | sx: siepe e bosco; dx: vigneto a filo strada |
| 1300 | SP35, tornante | grigio, bordi, delineatore di curva | dx: muro di sostegno a secco; uliveti |
| 1700 | SP35 | grigio chiaro, mezzeria tratteggiata | sx: terrazze di ulivi su muri a secco; dx: rete verde e bosco |
| 2100 | SP35 | grigio chiaro, rattoppi, tratteggiata | sx: bosco alto di latifoglie; dx: ulivi e cipressi |
| 2500 | SP35 | grigio medio, consumato, mezzeria sbiadita | bosco su entrambi i lati, prato alto |
| 2900 | SP35 | grigio, tratteggiata, bordi | uliveti su entrambi i lati |
| 3300 | Via Bisano | stretta, scura, nessuna segnaletica | sx: ulivi su scarpata; dx: vigneto |
| 3700 | Via Bisano (borgo) | stretta, scura | dx: case a filo strada; sx: scarpata erbosa |
| 4100 | Via Bisano | molto stretta, scura | galleria di alberi |
| 4500 | Via Bisano | stretta | siepi alte su entrambi i lati, vigneto a sx |
| 4900 | Pian di Castagnè | senza segnaletica | case con muri in sasso |
| 5300 | Via della Torre | incrocio con zebrature, bordi bianchi | conifere, rete metallica |
| 5700 | Via della Torre | grigio medio, bordi bianchi, niente mezzeria | sx: scarpata boscosa; dx: guardrail e uliveti a valle |
| 6100 | Via della Torre | come sopra | sx: bosco fitto; dx: guardrail |
| 6500 | Via della Torre | grigio, bordi bianchi | bosco a sx, prato e cipressi a dx |
| 6900 | Via della Torre | grigio, bordi | bosco misto e prato |
| 7300 | Castagnè | senza mezzeria, attraversamento pedonale | muro in sasso, cedro, case |

## Come è stato applicato

- Asfalto: `mat_road_village` (scuro, consumato, con più rappezzi) a 0–150 m e
  3050–4950 m; `mat_road_provincial` (grigio chiaro uniforme) sulla SP35 e su Via
  della Torre; `mat_road_weathered` a 2260–3050 m; `mat_road_resurfaced` a 6400–6790 m.
- Segnaletica orizzontale (rilievo del 5 dicembre ogni 50 m,
  `assets/mizzole-markings-streetview.json`, costruita da `track/road_markings.py`):
  - mezzeria sulla SP35 da 150 a 3060 m, tratto per tratto come nelle foto: tratteggiata
    (4,5 m pieni e 7,5 m vuoti), continua o doppia continua; nessuna mezzeria a
    2630–2780 m, dove è cancellata. Su Via della Torre: tratteggiata a 5080–5345 m,
    tratteggio corto (3 + 4,5 m) a 5535–5600 e 7070–7140 m, continua a 6950–7060 m;
  - bordi bianchi a 152–3060 m su entrambi i lati, poi a 5000–7140 m a sx e
    4950–7250 m a dx, 15 cm dentro il bordo, a
    tratteggio corto (1,5 + 1,5 m) davanti agli sbocchi laterali (940, 1020, 1040, 1600 e
    5315 m);
  - strisce pedonali a 1122 e 7326 m (mezzeria e bordi si fermano 1 m prima e dopo);
    cinque bande trasversali bianche da 6904 m prima di Castagnè;
  - Via Bisano (3060–4950 m) resta senza segnaletica, come nella realtà.
- Uliveti: 1150–1950 m e 2700–3450 m. Fasce boscate: 1950–2250 m a sx, 2350–2650 m
  su entrambi i lati, 3950–4300 m su entrambi i lati, 5550–6950 m a sx.
- Uliveti in filari (`GROVES` in `addon/vegetation_adapter.py`): appezzamenti di
  ~120 m, sesto 6,5 × 5,5 m, da 5,5 m fino a 16–34 m dal bordo, a 1150–1950 e
  2700–3450 m su entrambi i lati, a 5560–5700 e 6400–6900 m a dx (valle). Circa un
  appezzamento su cinque resta prato; esclusi vigneti, case e muri.
- Guardrail a doppia onda (rilievo del 5 dicembre ogni 50 m,
  `assets/mizzole-guardrails-streetview.json`): a dx 660–730, 1255–1295 (tornante),
  1565–1650, 2685–2740, 3045–3090, 5660–5870, 6045–6130, 6260–6405, 6560–6705 e
  6800–6920 m; a sx 695–725, 1020–1035, 1385–1466, 1527–1545 e 2545–2650 m.
- Muri a secco (`DRYSTONE_WALLS` in `addon/roadside_adapter.py`, controllati il
  4 dicembre 2026 sulle immagini apr 2026 / ago 2024):

  | m | Lato | Altezza | Distanza dal bordo | Note |
  |---|---|---|---|---|
  | 1298–1360 | dx | 1,8 m | 0,7 m | muro di sostegno dopo il guardrail del tornante, edera |
  | 1650–1760 | sx | 0,9 m | 3,5 m | terrazza di ulivi in cima alla scarpata |
  | 3095–3290 | sx | 1,4 m | 0,4 m | Via Bisano, muro di sostegno alto subito dopo l'incrocio |
  | 4870–4960 | dx | 1,0 m | 1,2 m | Pian di Castagnè, lungo le case |
  | 7250–7330 | sx | 1,15 m | 0,5 m | Castagnè, verso la piazza |

  Pietra calcarea grigio-beige (texture CC0 desaturata), con collisione.
- Recinzioni (rilievo del 5 dicembre, `assets/mizzole-fences-streetview.json`, 35 tratti,
  costruite da `addon/fence_adapter.py`).
  Quattro tipi con texture originali trasparenti (`assets/props/`, generate da
  `scripts/make_roadside_textures.py`), un pannello ogni 2,5 m:
  - rete a maglia romboidale verde, 1,1–2 m (la più comune: orti, giardini, campi);
    una rete parapalloni di 6 m a 5240–5320 m dx;
  - pannelli elettrosaldati verdi su muretto (5140–5200 m dx);
  - ringhiere a sbarre in ferro con punte, quasi sempre su un muretto di cemento, nei
    borghi (4195–4265, 4840–4990, 7095–7380 m);
  - legno: staccionata a due traverse (2985, 3535, 6460 m) e paletti con tre fili
    (2185–2300, 5155–5300, 5500–5570 m).
  Distanza dal bordo come nelle foto: 0,5–1,5 m se a filo strada, 2–6 m se arretrate;
  la rete a 1650–1760 m sx sta in cima al muro a secco. Nessun paletto finisce su
  un'altra strada o dentro una casa.
- Arredo stradale (`assets/mizzole-furniture-streetview.json`, 74 elementi, costruito da
  `addon/furniture_adapter.py`). Ogni riga dice se l'elemento è visto in Street View o
  aggiunto dove c'era posto (`source`: `street_view` o `placed`):
  - visti: lampioni a 960, 1005, 3530, 4990, 5100, 6947 e 7175 m; delineatori di curva
    (frecce bianche su nero, 25) a 690 m, al tornante (1280–1310 m) e nelle curve di Via
    della Torre (5665–6895 m); armadi tecnici a 944,
    952, 1760 e 2160 m; cartelli di pericolo (curva o generico) a 1230, 1960, 2970, 4710, 5370,
    5420, 6386 e 6585 m; cartelli blu di direzione a 3610, 5205 e 5505 m; contatore a
    3555 m; cestini su palo a 3660 m; specchio parabolico a 4905 m; panchine a 7356 e
    7367 m; cartello di attraversamento pedonale a 7320 m; cartello CASTAGNÈ a 6940 m;
  - aggiunti: lampioni sotto le luci CSP esistenti a 8, 34, 90, 7304, 7350 e 7363 m;
    cartelli fine MIZZOLE (165 m) e BISANO (3480 m); piazzola con cassonetto e campana
    del vetro a 1895–1907 m; cassonetti a 5118 e 5131 m; campana del vetro a 6800 m;
    bidoni porta a porta a 4436, 5588 e 7112 m; cestini a 4446 e 6925 m; panchina a
    4454 m; capitello votivo a 4884 m.
  Regole di posa: mai sulla carreggiata, cartelli rivolti verso chi arriva; cassonetti,
  campane, bidoni e panchine a 1,6–3 m dal bordo, armadi tecnici a 0,8–1,5 m come nelle
  foto; spostati più in là (fino a 1,6 m) se toccano muri, case o recinzioni.
- Siepi (`addon/vegetation_adapter.py`): dove a 7–25 m dalla strada restano almeno 40 m
  di prato vuoto, una siepe irregolare a 9–18 m con qualche albero e arbusti sparsi, così
  non restano grandi distese verdi spoglie.
