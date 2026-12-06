# Changelog

Formato basato su [Keep a Changelog](https://keepachangelog.com/it/1.1.0/); versionamento
[SemVer](https://semver.org/lang/it/). Ogni modifica che cambia i byte di un KN5 (golden)
deve essere annotata qui con il motivo.

## [Unreleased] — 0.1.0.dev0

### Corretto (profilo)
- Dune segnalate in gioco: chiave di progetto `continuous_grade_m` (lista di tratti in metri)
  e `geo.centerline.continuous_grade`, che rende ogni tratto una sola salita o discesa
  (Hermite con quota e pendenza invariate agli estremi). I metri si ricavano dal replay con
  `scripts/locate_screenshots.py` (due screenshot F8 da fermo, inizio e fine). Procedura nel
  manuale, capitolo 05 §15. Mizzole: 510–664 m, pendenza da 2–9 % ondulata a 3,5–5,5 %.
- Colpi nei tornanti: la carreggiata `1ROAD_main` è una griglia (4 colonne, sotto-sezioni dove
  la sezione ruota) invece di un quad non piano ogni 2 m. Bordi e quote invariati; picco
  verticale a 80 km/h sulle linee delle ruote da 1,56 g a 0,78 g. Le zone dell'asfalto ora
  usano la progressiva di ogni faccia (`vary_surfaces(road_face_stations)`).
- Buche del profilo altimetrico: `geo.centerline.repair_bumps` corregge solo i punti con raggio
  verticale sotto 100 m (chiave `bump_min_radius_m`), dove il LiDAR prende un fosso o una
  scarpata accanto all'asfalto. Mizzole: 12 buche in 8 tratti (548 m), 92,4 % del profilo
  identico, quota spostata al massimo di 0,63 m, salite e pendenze su 100 m invariate. Una
  levigatura uniforme è stata provata e scartata perché ammorbidiva anche le pendenze vere.

### Aggiunto
- Pubblicazione: manuale in italiano (`docs/manuale/`, 11 capitoli), `ATTRIBUZIONI.md`,
  rilascio pronto da installare (`release/`, `scripts/make_release.py`, `.blend` ripulito dai
  percorsi locali con `scripts/clean_blend_for_release.py`; metadati dei render tolti con
  `scripts/strip_image_metadata.py`), viste di controllo
  ricostruite dal KN5 (`scripts/render_kn5_views.py`), dati di ingresso pubblicabili in
  `track-sources/` e progetto d'esempio `projects/mizzole-castagne.json`.
- Prototipo Mizzole–Castagnè via Bisano: DTM offline, larghezze variabili stimate,
  terreno raccordato con bordi condivisi, contesto OSM e vegetazione originale.
- Partenza e arrivo visibili da cronoscalata, texture di superficie più dettagliate,
  UV corretti sulle facciate e spazio di rallentamento dopo il traguardo (ADR 0014).
- Tratto campione rifinito, primi 40–520 m (`addon/sample_section.py`), guidato dai
  riferimenti Street View in `docs/references/sample-section-0-500.md`: muri in sasso e
  intonaco nel paese, ponticello con parapetti e ringhiera, recinzione a paletti, fascia
  di bosco continua a sinistra sulla SP35, frutteto, filari di vigneto perpendicolari,
  pali della linea elettrica con cavi, ciuffi d'erba alta e prato verde. Solo sagome con
  alpha test e nastri a pochi triangoli, texture originali ≤ 512 px
  (`track/sample_textures.py`); rimosse le chiome a sfera del tratto. Bilancio
  complessivo: meno triangoli di prima.
- `scripts/render_sample_section.py`: anteprime prima/dopo del tratto campione
  (`--at` per viste lungo tutto il percorso).
- Vegetazione impostor su tutti i 7,4 km (`addon/impostors.py`, `addon/vegetation_adapter.py`):
  modelli CC0 di Poly Haven renderizzati in PNG trasparenti ≤ 512 px
  (`scripts/bake_vegetation_impostors.py`, `assets/vegetation/`) e montati a X.
  Sostituiscono tutte le chiome a sfera, i cespugli e le sagome procedurali. Ci sono
  uliveti e fasce boscate dove li mostra Street View
  (`docs/references/street-view-full-route.md`), erba alta e piante spontanee lungo le
  banchine, e una texture di prato fotografica ripetuta ogni 4 m su terreno e banchine.
- Asfalto per zone secondo Street View: borghi e Via Bisano scuri, consumati e
  rappezzati; SP35 e Via della Torre grigio chiaro. Linee di bordo dall'incrocio a 150 m;
  mezzeria tratteggiata, continua nelle curve strette.
- Orizzonte chiuso (`addon/horizon_adapter.py`): anelli a bassa densità fino a ~6,8 km
  oltre il terreno, così non si vede più il cielo sotto la linea delle colline.
- Grip e collisioni (ADR 0015): banchina `VERGE` 0.88, erba 0.74 senza damping (prima
  0.6 con damping 0.1, come la sabbia). Mesh invisibile `1WALL_proxy` per guardrail,
  muri, facciate, transenne e tronchi vicini alla strada.
- Triangoli totali: da ~472.000 a ~335.000.
- Asfalto senza piastrelle: UV allineati alla strada (una ripetizione ogni 16 m) e
  texture 1024×2048 sintetizzate da foto CC0 di Poly Haven, con corsie consumate,
  bordi polverosi e crepe sigillate (`scripts/prepare_surface_textures.py`,
  `assets/surfaces/`). La texture dei borghi è propria; le varianti sono calcolate con
  numpy.
- Prato su 16 m (prima 4 m), con scala e rotazione diverse per variante; banchina in
  ghiaia che sfuma nell'erba, con UV lungo la strada.
- Uliveti veri: alberi d'ulivo CC0 (`island_tree_02/03`) in impostor grigio-argento, in
  filari da circa 6 m nelle zone viste su Street View (~1.060 ulivi).
- Muri a secco rilevati su Street View a 1,3, 1,7, 4,9 e 7,3 km, con collisione;
  guardrail di Via della Torre da `assets/mizzole-guardrails-streetview.json`.
- Triangoli totali ~358.000; KN5 ~94 MB (texture più grandi).
- Boschetti tra i campi (`vegetation_adapter`): 88 gruppi di 5–12 latifoglie con
  cespugli al margine, a 24–115 m dalla carreggiata, lungo tutto il percorso e fuori da
  vigneti e uliveti (596 alberi). Generatore casuale a parte: le altre piante non si spostano.
- Boschi di sfondo più fitti (`backdrop_adapter`): un albero ogni ~200 m² invece di ~800,
  più alti al centro della macchia (da 6.079 a 13.260 alberi). Stesse texture di prima.
- Triangoli totali ~422.000; KN5 ~84 MB.
- Recinzioni da Street View (`addon/fence_adapter.py`, `assets/mizzole-fences-streetview.json`):
  35 tratti, ~2,5 km, di quattro tipi (rete romboidale verde, pannelli elettrosaldati,
  ringhiera a sbarre in ferro, staccionata o paletti con fili), con muretto in cemento
  dove c'è. Texture trasparenti originali in `assets/props/`
  (`scripts/make_roadside_textures.py`), 4 triangoli ogni 2,5 m.
- Arredo stradale (`addon/furniture_adapter.py`, `assets/mizzole-furniture-streetview.json`):
  74 elementi tra lampioni, delineatori di curva, cartelli di località, pericolo,
  direzione e attraversamento, cassonetti, campane del vetro, bidoni, cestini, panchine,
  armadi tecnici, specchio parabolico e un capitello votivo. Ogni riga dice se è visto in
  Street View o aggiunto (circa 1.700 triangoli, atlante 512 px).
- Segnaletica orizzontale rilevata ogni 50 m (`track/road_markings.py`,
  `assets/mizzole-markings-streetview.json`): mezzeria tratteggiata, continua o doppia
  tratto per tratto, bordi continui o tratteggiati agli sbocchi, due attraversamenti
  pedonali e bande trasversali prima di Castagnè. Sostituisce la regola sul raggio di curva.
- Guardrail rilevati di nuovo ogni 50 m: 15 tratti invece di 4, anche sulla SP35; muro di
  sostegno alto all'inizio di Via Bisano (3095–3290 m).
- Siepi dove restano almeno 40 m di prato vuoto a 7–25 m dalla strada (28 siepi, ~2,2 km).
- Collisione (`1WALL_proxy`) anche per recinzioni entro 9 m dal bordo e per cassonetti,
  campane, armadi e capitello; paletti di collisione per i lampioni.
- Triangoli totali ~472.000; KN5 ~98 MB.

### Corretto
- **UV di tutte le mesh sbagliate nel KN5** (causa vera di "buchi azzurri", sagome strane,
  asfalto "a piastrelle", edifici e alberi con texture strisciate): `blender_adapter`
  prendeva il riferimento alla mappa UV prima di `calc_tangents()`, che rialloca i dati
  della mesh, e poi leggeva memoria già liberata, cioè le tangenti appena calcolate. Ogni
  UV esportata era la coppia delle prime due componenti della tangente. Ora le UV si
  copiano prima del calcolo delle tangenti. Nuovo test Blender: le UV raccolte devono
  coincidere con quelle del percorso Python puro. Trovato confrontando uno screenshot in
  gioco con un render della geometria ricostruita dal KN5.
- Sagome scure accanto alla strada: le pareti e i paletti di collisione `1WALL_proxy`
  ora hanno anche un materiale del tutto trasparente con alpha test (il flag
  `renderable` da solo non bastava a nasconderli in gioco).
- "Buchi blu" all'orizzonte: dalla parte alta del percorso il bordo esterno
  dell'orizzonte, a sud e a est/ovest, stava sotto l'altezza degli occhi. Un anello di
  chiusura resta ora sempre sopra il punto più alto della strada (~11 km, dentro il far
  plane VR).
- Erba alta in banchina: una sola fascia per lato, più bassa e interrotta, invece di
  due fasce continue che sembravano una siepe.
- Giunzioni a T alle due estremità della strada (partenza Mizzole, arrivo Castagnè): il
  terreno chiudeva la testata con un solo lato lungo, mentre asfalto e banchine la
  chiudono con tre. Ora il terreno usa gli stessi punti e non lascia fessure.
- Nuovo `scripts/scan_sky_holes.py`: raggi dall'occhio del pilota lungo tutto il
  percorso, con il culling delle facce posteriori come in AC. Sulla build: 66 raggi su
  ~6,7 milioni, tutti radenti su spigoli di pali e muro; nessun buco visibile nei render.
- Niente pozzanghere RainFX sull'asfalto (`assets/mizzole-csp.ini`): sotto la pioggia
  riflettevano il cielo a chiazze e sulla strada potevano sembrare buchi azzurri.
  L'asfalto ora si bagna in modo uniforme (`SOAKING_MATERIALS`).
- Con la pioggia colline di sfondo, prati, banchine, alberi, ulivi, viti e muri a secco
  restano opachi (`ROUGH_MATERIALS`): non erano elencati e CSP poteva renderli lucidi,
  con riflessi del cielo a chiazze.
- Ricerca su fonti e licenze (moppius, I-Rinka, semiloker, KinG-InFeT, actools, RaduMC, leBluem).
- Specifica di lavoro del formato KN5 con livelli di certezza per campo.
- ADR 0001–0010, requisiti, MVP, architettura, rischi, roadmap, strategia di test.
- `core`: modello intermedio, conversione delle coordinate, baking delle mesh, diagnostica, `ac_track.json`.
- `kn5`: primitive binarie validate, writer v5 deterministico e atomico, reader diagnostico v5/v6.
- `track`: `surfaces.ini`, `ui_track.json`, encoder PNG e immagini placeholder, pacchetto con manifest,
  installazione sicura (dry-run, backup, nessuna sovrascrittura di contenuti altrui).
- `validation`: regole su helper, superfici, mesh, materiali e scala.
- Add-on Blender (Validate / Export / Install), script headless, scena demo originale.
- Test: unit, round-trip, golden (`actx_demo_ring.kn5`, sha256 `266d4a99…76a8`), integrazione Blender headless.

### Aggiunto — strade reali da OpenStreetMap
- `geo/`: parser OSM XML/Overpass JSON, concatenazione delle way con taglio per nodi, proiezione
  Transverse Mercator locale (Krüger 6° ordine), centerline con spline Catmull-Rom centripeta e
  levigatura opzionale, generatore della strada (carreggiata, banchine, barriere, helper).
- CLI: `osm-fetch`, `osm-centerline`, `road`. Script Blender rinominato `build_scene_blend.py`
  (`--centerline`).
- `scenespec.py`: struttura comune a demo e strade (refactor senza cambiare i byte del golden).
- Documenti: `osm-import.md`, ADR 0011–0012; aggiornati requisiti, roadmap, rischi, licenze.

### Corretto
- `map.png`, `outline.png` e `preview.png` erano specchiati in verticale (sud in alto); ora il nord è in alto.
  Non visibile sull'anello demo, che è simmetrico.
- `kn5/reader.py`: ripristinato l'import di `Path`, rimosso per errore.

### Non verificato
- Caricamento in Assetto Corsa: nessun test in gioco a quella data (1 dicembre 2026). Dal 4–5
  dicembre il tracciato Mizzole – Castagnè è provato in gioco, in VR con CSP: vedi
  `docs/test-reports/`.
