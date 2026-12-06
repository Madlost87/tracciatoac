# Strade reali da OpenStreetMap

Stato: **sperimentale**. Planimetria da OSM: ✅. Quote (heightmap/DTM): ⬜ prossimo passo, per ora
la strada è piatta. Test in gioco: ⬜.

```text
openstreetmap.org          ac-track-exporter                           ac-track-exporter / Blender
  way id + nodi  ──►  osm-fetch ──► file .osm.json ──► osm-centerline ──► .centerline.json ──► road ──► pacchetto circuito
  (o Export .osm) ────────────────────────────┘                          (metri locali)    └─► build_scene_blend.py ──► .blend da ritoccare
```

## 1. Scegliere la strada su openstreetmap.org

1. Apri https://www.openstreetmap.org e zooma sulla strada.
2. Clicca sulla strada con lo strumento **"Interroga elementi"** (icona `?`), oppure fai clic destro
   e scegli *Interroga elementi*. Appare "Percorso **123456789**": quello è il **way id**.
3. Una strada di 4–5 km è spezzata in molte *way* (cambi di nome, ponti, limiti di velocità…).
   Annota tutti gli id dal punto di partenza a quello di arrivo. L'ordine e il verso non contano:
   il programma li concatena da solo, ma devono essere **collegati estremo con estremo**.
4. Se il tratto inizia o finisce a metà di una way, apri la way, guarda i suoi **nodi**
   (link "Nodi" nella pagina della way) e annota l'id del nodo di partenza e di arrivo.

Se le way si diramano o non si toccano, il programma si ferma con un errore che indica i nodi coinvolti.
Non tenta mai di indovinare.

## 2. Ottenere i dati

**A — Da riga di comando (Overpass API)**:
```bash
ac-track-exporter osm-fetch --way 123456789,123456790 --way 123456791 --out mia_strada.osm.json
```
Viene inviata **solo** la lista degli id a `overpass-api.de` (via HTTPS, User-Agent generico
`ac_track_exporter/<versione>`). Gli id identificano comunque un luogo: lanciare il comando significa
accettare che quel server lo veda. Si può usare un altro endpoint con `--endpoint https://…`.

**B — A mano**: su openstreetmap.org *Esporta* → area piccola → file `.osm`; oppure JOSM → *Salva come*.
Funzionano anche file Overpass in formato XML o JSON.

Nessun test e nessun altro comando usa la rete.

## 3. Generare la linea centrale

```bash
ac-track-exporter osm-centerline mia_strada.osm.json \
    --way 123456789,123456790,123456791 \
    --start-node 1111 --end-node 2222 \     # facoltativi: taglia il tratto
    --width 6.5 \                           # facoltativo: larghezza misurata (consigliato)
    --smooth 6 \                            # facoltativo: levigatura (vedi §4)
    --out mia_strada.centerline.json
```
- **Senso di marcia**: dal nodo di partenza a quello di arrivo; `--reverse` per invertirlo.
- **Larghezza** (in ordine di priorità): `--width` > tag OSM `width` > `lanes × 3,25 m` > default
  per `highway=*` (es. secondary 6,5 m). Quando si usa il default compare l'avviso `OSM_WIDTH_DEFAULT`:
  meglio misurarla (ortofoto, rotella metrica).
- Il file ottenuto contiene **coordinate reali**: è escluso da git (`*.centerline.json`, `*.osm*`).
  Conservalo fuori dal repository.

## 4. Fedeltà della geometria e levigatura

- Precisione tipica di OSM: 1–3 m in planimetria. Le curve sono descritte da **corde** (segmenti
  dritti tra nodi), quindi agli attacchi delle curve ci sono piccoli spigoli.
- Senza `--smooth`, la linea è una spline Catmull-Rom centripeta che **passa esattamente per ogni nodo
  OSM**. Agli attacchi delle curve può stringere il raggio. Test sintetico: arco reale R = 60 m,
  minimo misurato 47 m.
- Con `--smooth σ` (metri) la linea viene levigata con una gaussiana lungo il percorso. Il programma
  riporta lo **scostamento massimo** introdotto (`CL_SMOOTH_SHIFT`) e avvisa sopra 1 m. Nel test:
  σ = 4 m → raggio minimo 55 m, scostamento 0,16 m; σ = 8 m → 59 m e 0,54 m.
  Valore consigliato per partire: **4–6 m**, poi controllare i tornanti.
- `CL_TIGHT_TURN`: un raggio minore di metà larghezza + 1 m fa "piegare" i bordi della carreggiata
  (tornanti stretti o errori di mappatura). Correggere la geometria o ridurre la larghezza.
- Per una replica più fedele dei dati OSM servirà ridisegnare il tracciato su ortofoto o usare
  una traccia GPS (roadmap).

## 5. Costruire il circuito

**Senza Blender** (verifica rapida, strada piatta):
```bash
ac-track-exporter road mia_strada.centerline.json build/ --slug mia_strada --name "Mia Strada"
```
**Con Blender** (per vedere e ritoccare):
```bash
blender --background --factory-startup --python scripts/build_scene_blend.py -- \
    --centerline mia_strada.centerline.json --save build/mia_strada.blend
```
Poi si apre il `.blend`, si aggiungono oggetti a mano (case, alberi, muretti) rispettando le
convenzioni di [blender-data-model.md](blender-data-model.md) e si esporta con il pannello **AC Track**.

Contenuto generato: `1ROAD_main` (carreggiata), `1GRASS_verge_L` e `2GRASS_verge_R` (banchine erbose
di 3 m, bordo esterno 10 cm più basso), `1WALL_rail_L` e `2WALL_rail_R` (barriere alte 0,8 m, `--no-walls`
per toglierle) e gli helper:

| Helper | Posizione (distanza dall'inizio) |
|---|---|
| `AC_PIT_0` | 10 m, metà destra della carreggiata |
| `AC_START_0` | 20 m |
| `AC_TIME_0_L/R` | 40 m, ai lati della strada (solo anelli chiusi) |
| `AC_AB_START_L/R`, `AC_AB_FINISH_L/R` | via e arrivo del cronometraggio A→B (strade aperte; posizioni nel manuale, cap. 09) |
| `AC_HOTLAP_START_0` | 5 m negli anelli chiusi; sulla griglia nelle strade aperte |

## 6. Limiti attuali

- **Strada piatta** (z = 0): OSM non contiene quote. Il prossimo passo è campionare un DTM
  (consigliato LiDAR regionale 1–2 m, CC BY / IODL) lungo l'asse e per il terreno circostante.
  Le coordinate di origine salvate nella centerline (`origin.lat/lon`) servono proprio a questo.
- **Cronometraggio su strade aperte (A→B)**: non è verificato come AC gestisca un percorso che
  non torna al traguardo. Le guide della comunità citano nomi di helper specifici per i percorsi
  punto-punto, che **non** abbiamo ancora verificato e quindi non generiamo. Per il primo test in gioco basta
  controllare guida, spawn e collisioni.
- Larghezza costante su tutto il tratto (`OSM_WIDTH_VARIES` se i tag differiscono).
- Ponti e gallerie (`bridge=*`, `tunnel=*`) vengono segnalati, non modellati.
- Niente incroci, marciapiedi, segnaletica o pendenza trasversale: si aggiungono a mano in Blender.
- Lunghezza: 5 km con campionamento di 2 m sono circa 2 500 campioni per striscia, molto sotto il limite
  di 65 536 vertici per mesh. Prestazioni in gioco non verificate.

## 7. Licenza dei dati (ODbL)

I dati OSM sono © OpenStreetMap contributors, licenza **ODbL 1.0**. In sintesi
(dettagli in [licensing.md](licensing.md) §OSM):
- il circuito (KN5 e cartella) è un *Produced Work*: serve l'**attribuzione**. Il programma la
  scrive automaticamente nella `description` di `ui_track.json`; aggiungila anche nella pagina di
  pubblicazione del mod;
- il file `.centerline.json` è un *Derivative Database*: se lo pubblichi, va rilasciato con ODbL.

## 8. Riferimenti tecnici

- Proiezione: Transverse Mercator con serie di Krüger al 6° ordine (Karney 2011), meridiano centrale e
  origine nel centro del percorso, k0 = 1 ([ADR 0012](decisions/0012-local-projection.md)).
  Verificata con i valori geodetici noti (arco di meridiano a 45° N = 4 984 944,378 m; UTM 32N a 45° N
  9° E = 4 982 950,400 m) e con round trip < 1 mm.
- Spline: Catmull-Rom centripeta (α = 0,5), costruzione di Barry-Goldman.
- Codice: `src/ac_track_exporter/geo/`. Test: `tests/unit/test_geo_*.py`, `test_road_builder.py`,
  `tests/integration/test_osm_pipeline.py`. Il file di test `tests/fixtures/synthetic_road.osm`
  è **inventato** (non sono dati OSM reali).
