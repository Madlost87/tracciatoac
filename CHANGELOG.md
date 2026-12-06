# Changelog

Formato basato su [Keep a Changelog](https://keepachangelog.com/it/1.1.0/); versionamento
[SemVer](https://semver.org/lang/it/). Ogni modifica che cambia i byte di un KN5 (golden)
deve essere annotata qui con il motivo.

## [Unreleased] — 0.1.0.dev0

### Cambiato
- Cronometraggio A→B con la convenzione dei mod di cronoscalata: le strade aperte hanno
  `AC_AB_START_L/R` (40 m; a Mizzole 60 m) e `AC_AB_FINISH_L/R` (30 m prima della fine; a
  Mizzole 100 m) al posto di `AC_TIME_0`/`AC_TIME_1`, più `AC_HOTLAP_START_0` dietro la via
  (a Mizzole sulla griglia, 34 m). I circuiti chiusi tengono `AC_TIME_0` e
  `AC_HOTLAP_START_0`. I portali di partenza e arrivo stanno sui nuovi helper. Tolto
  l'avviso `ROAD_OPEN_TIMING`; nuovo errore `HELPER_AB_UNPAIRED`; `HELPER_TIME_MISSING` ora
  accetta anche la coppia A→B. Il palo di ogni porta sta 1 m fuori dal bordo reale in quel
  punto (prima: metà della larghezza nominale della strada).
- `data/map.ini` generato con `map.png` (`render_map_ini`, `images.top_down_frame`): WIDTH,
  HEIGHT, MARGIN 20, SCALE_FACTOR (m per pixel), X/Z_OFFSET, come le mappe Kunos e dei mod
  di cronoscalata. La carreggiata nella mappa è ingrossata di 2 pixel per lato, così resta
  leggibile su 7 km.
- `ui_track.json` ha `geotags` (`["45.486085 N", "11.082858 E"]`) dall'origine della linea
  centrale (`TrackMetadata.geotags`, `ui.format_geotags`): CSP e Sol li usano per sole,
  luna e fuso orario.

### Corretto (profilo)
- Pianoro seguito da discesa: nuova chiave di progetto `forced_grade_m` (lista di
  `[da_m, a_m, pendenza_%, ricongiungimento_m]`) e `geo.centerline.forced_grade`, che
  impone una salita o discesa che il DTM non mostra e poi torna alle quote misurate. Mizzole,
  da tre screenshot in gioco: 682–724 m diventa un pianoro continuo (`continuous_grade_m`),
  724–798 m scende con continuità all'1,5 % anche se il DTM è piatto (10,03 → 10,05 m):
  10,03 m a 724, 9,57 a 760, 8,92 a 798; da lì ritorna alle quote reali a 880 m (pendenza
  massima +3 %). Procedura nel manuale, capitolo 05 §15.5.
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
- Notte (`track/mizzole_lighting.py`, `addon/furniture_adapter.py`): 79 lampioni alti 8 m
  (7 visti su Street View, 72 aggiunti) con una luce CSP ciascuno, presa dalla posizione
  della testa del lampione (portata 40 m, `SPOT` 140); al massimo ~110 m tra due lampioni
  (test: ≤ 115 m). Le due luci dei portali restano fisse. Accensione sull'altezza del sole
  (`CONDITION` con LUT 83° → 94°). `[LIGHT_POLLUTION]`: bagliore del cielo di Verona.
- Evento: 12 lucette LED degli organizzatori su paletti da 1 m in 6 curve pericolose, rossa
  lampeggiante all'esterno e verde fissa all'interno (materiali `mat_led_red`/`_green`,
  accesi da CSP); 10 bidoni col fuoco dei tifosi (`Particles_Bonfire` di CSP, sempre accesi,
  braci `mat_fire_glow`).
- Fumogeni dei tifosi: tipo di arredo `flare` (varianti `red`, `pink`, `yellow`, `green`,
  `blue`), senza mesh; la build scrive `[ACTX_FLARE_k : Particles_Flare]` con `Position` e
  `Color` (modello CSP di `common/particles_track.ini`: fumo colorato, scintille, luce
  tremolante di 12 m), attivi giorno e notte. 12 fumogeni accanto ai bidoni e all'arrivo.
- Cartelloni degli sponsor: tipo di arredo `sponsor`, varianti `md_banner` (Carrozzeria
  Autofficina Revisioni MD), `sempre_se` (Gruppo Sempre Se' Mizzole) e `md_logo`
  (cartello quadrato). Striscioni 2,6 × 1,3 m su due paletti di legno, bordo basso a
  0,35 m, lungo la banchina e girati di 25° verso chi arriva; cartello 0,9 m su un palo di
  2,35 m. Materiale proprio `mat_sponsor_<variante>`, oggetti
  `SCENERY_props_sponsor_<variante>`, senza collisione. Texture in `assets/sponsors/` da
  `scripts/make_sponsor_textures.py`. 16 cartelloni a partenza, arrivo e vicino ai tifosi,
  all'interno delle curve. Arredo: da 74 a 190 righe.
- Dieci moduli di confine per i prati aperti (`track/boundary_modules.py`,
  `addon/fence_adapter.py`, `scripts/plan_boundaries.py`, `assets/mizzole-boundaries.json`):
  `muro_edera`, `muretto_cancellata`, `aiuola`, `siepe_lauro`, `vigneto_pali`,
  `rete_pali_legno`, `muretto_secco_lavanda`, `staccionata_croce`, `siepe_spontanea`,
  `paracarri_catena`. 71 righe, ~2,5 km su 20 tratti di prato aperto classificati con il
  `landuse` OSM e la distanza dalle case; almeno 1,2 m dal bordo, +1 m all'esterno delle
  curve. Le parti morbide (edera, fiori, lavanda, rovi, catena) sono
  `SCENERY_boundary_soft_*`, senza collisione. Nove texture nuove in `assets/props/`
  (`scripts/make_roadside_textures.py`).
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
- Radici degli alberi sospese sui pendii: `impostors.ground_card_feet` (materiali in
  `GROUNDED_MATERIALS`), chiamata alla fine della vegetazione in `build_real_road.py`, porta
  i due angoli bassi di ogni carta di albero, ulivo, arbusto ed erba di banchina 15 cm sotto
  il terreno; la cima resta dov'era. Mizzole: 42.578 carte, 36.693 angoli abbassati, nessuna
  carta più sospesa (prima ~27 % degli angoli degli ulivi, fino a 2 m; scarto massimo
  corretto su tutte le carte 8,6 m).
- Luci notturne: non più otto luci fisse nei due borghi, ma una per lampione (vedi
  "Aggiunto").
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
