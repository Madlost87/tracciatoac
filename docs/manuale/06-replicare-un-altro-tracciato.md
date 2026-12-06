# 06 — Replicare il metodo su un'altra strada

Questo capitolo spiega come usare lo stesso strumento per costruire **un'altra strada reale**.
Si presuppone che tu abbia già fatto una volta la build di Mizzole – Castagnè seguendo
[05-costruire-il-tracciato.md](05-costruire-il-tracciato.md): ambiente Python, Blender 4.5
portable e comandi di base devono già funzionare.

## 0. Prima di cominciare: quanto lavoro è, onestamente

Lo strumento ha due anime:

1. una parte **generica**, che funziona per qualsiasi strada: linea centrale da
   OpenStreetMap, quote da un DTM, carreggiata con banchine, terreno cucito ai bordi,
   orizzonte, collisioni, scrittura del KN5 e del pacchetto, installazione;
2. una parte **scritta apposta per Mizzole – Castagnè**: dove stanno i muri a secco, gli
   uliveti, il Bar Sport alla partenza, la chiesa di Castagnè, i trattori nei campi, le
   strisce, i cartelli, le recinzioni, le luci notturne, il sistema di coordinate del DTM
   veneto. Questi dati sono **dentro il codice** (numeri in metri dalla partenza o indici di
   campione) oppure in file JSON di `assets/` con nomi fissi.

Non esiste (ancora) un file di configurazione che separi le due cose. Per un'altra strada
bisogna quindi **modificare il codice** in una decina di file, seguendo la lista di controllo
del paragrafo 9. Alcuni di quei punti, se dimenticati, **fanno fallire la build**; altri non
danno errore ma mettono oggetti di Mizzole nel posto sbagliato della tua strada (un muro di
paese a 40 m dalla partenza, un parapetto di ponte a 120 m, un bar con l'insegna "BAR SPORT").

Stima dello sforzo (indicativa, per chi ha già familiarità con il progetto):

| Obiettivo | Lavoro | Stima |
|---|---|---|
| strada piatta da OSM, per provare il tracciato in gioco | solo comandi | meno di un'ora |
| strada con quote e terreno reali, scenografia generica (alberi casuali, nessun arredo rilevato) | dati DTM + modifiche "obbligatorie" della lista | da mezza giornata a un paio di giorni, soprattutto per procurarsi e convertire il DTM |
| risultato paragonabile a Mizzole (muri, recinzioni, strisce, cartelli, vegetazione per tratti) | rilievo Street View ogni 50 m + nuovi file JSON + tutte le modifiche della lista + diversi giri di prova | più giorni di lavoro |

Sono stime, non misure. Il tracciato di Mizzole ha richiesto diversi giorni di iterazioni
(vedi [02-storia-e-metodo.md](02-storia-e-metodo.md)).

**Consiglio pratico**: lavora su un ramo git separato (`git switch -c strada-<nome>`), così le
modifiche al codice non si mescolano con il tracciato di Mizzole e puoi sempre tornare indietro.

## 1. Scegliere la strada

Criteri che rendono il lavoro molto più semplice:

- **percorso da A a B** senza ripassare due volte nello stesso punto: la build gestisce strade
  aperte (punto-punto); gli anelli chiusi passano dal comando `road` ma non sono stati provati
  con `build_real_road.py`;
- **lunghezza almeno di ~6,6 km**, oppure accetta di correggere subito il punto 9.B1 della
  lista: alcuni oggetti sono piazzati a indici fissi della linea centrale fino al campione
  3285 (circa 6.570 m), e su una strada più corta la build va in errore `IndexError`;
- **DTM disponibile con licenza aperta** (paragrafo 3): è il vincolo più forte. Senza quote
  si può fare solo la strada piatta;
- strada ben mappata su OSM, senza incroci complicati da modellare (gli incroci non vengono
  costruiti: le strade laterali semplicemente non ci sono);
- una fonte per le larghezze (paragrafo 4), anche solo approssimata;
- copertura Street View recente, se vuoi rilevare arredo e segnaletica.

## 2. Il percorso da OpenStreetMap

Il procedimento base è in [docs/osm-import.md](../osm-import.md). In breve:

1. su https://www.openstreetmap.org usa *Interroga elementi* e annota gli **id delle way**
   dalla partenza all'arrivo (una strada di qualche chilometro è spezzata in molte way);
2. se il tratto inizia o finisce a metà di una way, annota anche l'id del **nodo** di partenza
   e di arrivo;
3. le way devono toccarsi estremo con estremo: diramazioni e buchi sono errori, il programma
   non indovina mai ([route.py:63-98](../../src/ac_track_exporter/geo/route.py)).

### 2.1 Scaricare le way

```powershell
.\.venv\Scripts\python.exe -m ac_track_exporter.cli osm-fetch --way 111111,222222 --way 333333 --out build\mia-strada\mia_strada.osm.json
```

Il comando invia **solo** la lista degli id a `overpass-api.de` (o all'`--endpoint` che indichi)
e salva la risposta ([cli.py:105-121](../../src/ac_track_exporter/cli.py)). In alternativa puoi
esportare un file `.osm` dal sito o da JOSM. I file `*.osm` e `*.osm.json` sono esclusi da git.

### 2.2 Controllare la linea centrale

```powershell
.\.venv\Scripts\python.exe -m ac_track_exporter.cli osm-centerline build\mia-strada\mia_strada.osm.json --way 111111,222222,333333 --start-node 1111 --end-node 2222 --smooth 4 --out build\mia-strada\mia_strada.centerline.json
```

Stampa lunghezza, numero di campioni e gli avvisi: `CL_TIGHT_TURN` (tornante più stretto di
metà carreggiata + 1 m), `CL_SMOOTH_SHIFT` (la levigatura sposta la linea di oltre 1 m),
`OSM_BRIDGE`/`OSM_TUNNEL` (ponti e gallerie non vengono modellati). `--smooth 4` riproduce la
levigatura usata dalla build reale ([build_real_road.py:83](../../scripts/build_real_road.py):
un campione ogni 2 m, sigma 4 m). Usa `--reverse` se vuoi guidare nell'altro senso.

Se vuoi vederla subito in gioco, il comando `road` costruisce un pacchetto con la strada
**piatta** (quota zero), banchine e barriere, senza Blender:

```powershell
.\.venv\Scripts\python.exe -m ac_track_exporter.cli road build\mia-strada\mia_strada.centerline.json build\mia-strada\piatta --slug actx_mia_strada_piatta --name "Mia strada (piatta)" --replace
```

È un buon controllo della planimetria e del senso di marcia prima di investire tempo nel resto.

### 2.3 Creare `route.json`

La build reale **non** usa il `.centerline.json`: legge `route.json` nella cartella sorgente,
con la sequenza dei nodi OSM ([build_real_road.py:75-81](../../scripts/build_real_road.py)).
Il repository non ha un comando che lo scriva; il formato richiesto è semplice:

| Chiave | Tipo | Note |
|---|---|---|
| `node_ids` | lista di interi | nodi OSM nell'ordine di marcia |
| `coordinates` | lista di `[lon, lat]` | **longitudine prima**, come in GeoJSON |
| `way_ids` | lista di interi | way usate |
| altre chiavi (`name`, `status`, ...) | qualsiasi | ignorate dalla build |

Questo script (da salvare fuori dal repository, per esempio `crea_route.py`) usa le funzioni
del progetto per concatenare le way esattamente come `osm-centerline` e scrive `route.json`.
È stato provato sul file di test `tests/fixtures/synthetic_road.osm`:

```python
import json
import sys
from pathlib import Path

from ac_track_exporter.geo.osm import load_osm
from ac_track_exporter.geo.route import build_route

osm_file, out_file = sys.argv[1], sys.argv[2]
ways = [111111, 222222, 333333]          # i tuoi way id
route = build_route(load_osm(osm_file), ways, start_node=1111, end_node=2222)  # nodi facoltativi
Path(out_file).write_text(json.dumps({
    "node_ids": route.node_ids,
    "coordinates": [[lon, lat] for lat, lon in route.latlon],
    "way_ids": route.way_ids,
}, indent=1), encoding="utf-8")
print(len(route.node_ids), "nodi")
```

```powershell
.\.venv\Scripts\python.exe crea_route.py build\mia-strada\mia_strada.osm.json ..\track-sources\mia-strada\route.json
```

Se ti serve invertire il senso di marcia, aggiungi `reverse=True` a `build_route`.

## 3. Il DTM: quote del terreno

### 3.1 Che cosa si aspetta il codice

- **Formato**: griglie **ESRI ASCII** (`.asc`), con sei righe di intestazione
  (`ncols`, `nrows`, `xllcorner`/`xllcenter`, `yllcorner`/`yllcenter`, `cellsize`,
  `nodata_value`) e poi le quote, righe da nord a sud ([dtm.py:28-59](../../src/ac_track_exporter/geo/dtm.py)).
- Tutte le tessere in `dtm\` devono avere **la stessa dimensione di cella** e una griglia
  **allineata** ([dtm.py:81-87](../../src/ac_track_exporter/geo/dtm.py)). Ogni tessera al
  massimo 25 milioni di celle ([dtm.py:47](../../src/ac_track_exporter/geo/dtm.py)); in
  pratica conviene restare molto sotto, perché le quote vengono caricate come numeri Python
  (le tessere venete sono 400 × 400 celle da 5 m).
- Il campionamento è bilineare e **non inventa mai quote**: un punto fuori copertura o su
  NoData solleva `TerrainError` ([dtm.py:89-112](../../src/ac_track_exporter/geo/dtm.py)).
- **Copertura necessaria**: tutta la linea centrale, e il terreno fino ad almeno metà
  carreggiata + 6 m dal bordo; oltre, i punti senza dati vengono solo scartati
  ([build_real_road.py:219-227](../../scripts/build_real_road.py)). Senza `background-20m.asc`
  il terreno si estende per 120 m dalla strada con una griglia da 10 m: conviene che il DTM
  fine copra almeno questa fascia. Con il file di sfondo il terreno arriva a 1 km
  ([righe 199-200](../../scripts/build_real_road.py)).
- `background-20m.asc` (facoltativo) è una griglia più grossolana, **nello stesso sistema di
  coordinate**, usata dove il DTM fine non arriva e per l'orizzonte.

Una risoluzione di 1–5 m va bene; il LiDAR a 1 m va spesso ricampionato (per dimensione dei
file e tempi), 5 m è quanto usato a Mizzole.

**Buche del DTM.** Dove la linea di OpenStreetMap si allontana di qualche metro dall'asse vero
(strade strette, a una corsia), il DTM prende ogni tanto un fosso o una scarpata accanto
all'asfalto: in gioco sono buche secche. La build le corregge **solo dove stanno** con
`repair_bumps` ([centerline.py](../../src/ac_track_exporter/geo/centerline.py)): cerca i
punti con raggio verticale sotto `bump_min_radius_m` (chiave facoltativa del file di
progetto, predefinita **100 m**), li rimodella con un margine di circa 20 m e lascia ogni
altro punto identico, con quota e pendenza agganciate ai due lati. A Mizzole: 12 buche in 8
tratti (548 m), quota spostata al massimo di 0,63 m, salite e pendenze su 100 m invariate. I
tratti corretti sono elencati in `bumps_repaired_m` nel file `*.centerline.json`. Alzare il
valore (150 m) corregge anche le zone più lievi; 0 disattiva la correzione. Una levigatura
uniforme di tutto il profilo è stata provata e scartata: ammorbidiva anche le pendenze vere.

### 3.2 Il sistema di coordinate: il punto da cambiare

Le coordinate del DTM sono in metri (est, nord) di una proiezione cartografica. Il codice
attuale **presuppone il sistema del Veneto**:

```python
east, north = tm_forward(lat, lon, 12.0)
# Veneto Fuso 12: k=1, lon0=12, false easting=3,000,000 m.
return terrain.sample(east + 3_000_000.0, north)
```

([build_real_road.py:90-100](../../scripts/build_real_road.py)). Corrisponde a
**EPSG:7795, RDN2008 / Zone 12 (E-N)**: Mercatore Trasverso con meridiano centrale 12° E,
fattore di scala 1, falso est 3.000.000 m, come dichiarato anche in
`background-provenance.json` della cartella sorgente. Le intestazioni delle tessere di
Mizzole (`xllcenter 2928002.5`, `yllcenter 5040002.5`) sono infatti in quel sistema. Il
codice usa l'ellissoide WGS84 senza trasformazioni di datum: per RDN2008/ETRS89 la differenza
è sotto il metro, trascurabile rispetto a celle da 5 m.

Ogni regione pubblica i suoi DTM in un sistema diverso: molte usano UTM fuso 32 o 33 in
ETRS89/RDN2008, alcune ancora il vecchio Gauss-Boaga (datum Roma40/Monte Mario). Controlla
sempre i metadati del download. Tre casi:

| DTM fornito in | Che cosa fare |
|---|---|
| RDN2008 / Zone 12 (EPSG:7795), come il Veneto | nulla |
| UTM fuso 32 o 33, datum ETRS89 o RDN2008 (per esempio EPSG:25832, 25833, 7791, 7792, 6707, 6708) | sostituire le righe 92-100 con la funzione UTM che il progetto ha già, [projection.py:123-130](../../src/ac_track_exporter/geo/projection.py). Esempio per il fuso 32: `east, north, _ = utm_forward(lat, lon, 32)` e poi `terrain.sample(east, north)` / `background.sample(east, north)` (il falso est di 500.000 m è già incluso), più `utm_forward` nell'import di riga 25 |
| Gauss-Boaga, Roma40 (EPSG:3003/3004) o altro datum non WGS84 | **non** basta cambiare i parametri: lo spostamento di datum vale decine di metri. Riproietta prima il DTM in un sistema ETRS89 (UTM o lo stesso EPSG:7795) con QGIS (*Raster → Proiezioni → Riproietta*) o con GDAL (`gdalwarp`), poi applica la riga precedente |

Per convertire un GeoTIFF in ESRI ASCII: QGIS, *Esporta → Salva come...*, formato
"Arc/Info ASCII Grid", oppure `gdal_translate -of AAIGrid`. QGIS e GDAL sono strumenti
esterni, non necessari per Mizzole.

Altri punti legati al DTM veneto, da aggiornare:

- testo della fonte e attribuzione nella linea centrale e nel `ui_track.json`
  ([build_real_road.py:110-117](../../scripts/build_real_road.py)): la licenza della tua
  fonte potrebbe richiedere un testo preciso (vedi [04-dati-e-fonti.md](04-dati-e-fonti.md));
- `"background_source_cell_m": 25` nel riepilogo è scritto a mano
  ([riga 481](../../scripts/build_real_road.py)): solo un'etichetta, ma correggila.

## 4. Le larghezze

### 4.1 Come funziona oggi

Per ogni campione della linea centrale la build cerca il segmento più vicino di
`regional-roads.geojson` e ne legge l'attributo `c_largh`, la **classe di larghezza** della
Carta Tecnica Regionale veneta ([build_real_road.py:120-146](../../scripts/build_real_road.py)):

| `c_largh` | Larghezza assegnata | Dopo il fattore 1,5 |
|---|---|---|
| 1 | 3,2 m | 4,8 m |
| 2 | 4,5 m | 6,75 m |
| 3 | 6,5 m | 9,75 m |
| 4 | 8,5 m | 12,75 m |
| nessun segmento entro 15 m, o codice diverso | 4,5 m (ripiego) | 6,75 m |
| progressiva 3.100–4.890 m (Via Bisano, a mano) | 2,8 m | 4,2 m |

Tre dettagli importanti:

- il file è **obbligatorio**: viene aperto senza controllo, e se non ha alcun segmento il
  calcolo del minimo fallisce (`ValueError: min() arg is an empty sequence`);
- le coordinate sono lette come **`[lon, lat]` in WGS84** (righe 126-127), non nel sistema del
  DTM;
- tutte le larghezze vengono **moltiplicate per 1,5** (`width_scale`, [riga 145](../../scripts/build_real_road.py))
  e poi levigate lungo la strada (sigma 8 m). È una scelta di guidabilità presa per Mizzole: la
  strada in gioco è più larga di quella vera. Valuta tu se tenerla.

### 4.2 Per un'altra strada

- **Altra regione italiana con un grafo stradale con classi di larghezza**: esportalo in
  GeoJSON WGS84 e rinomina o rimappa l'attributo in `c_largh`, oppure cambia la tabella di
  riga 137.
- **Nessun dato di larghezza**: crea un `regional-roads.geojson` con un solo elemento che
  ricalca il percorso e una classe fissa. Questo esempio (provato) lo ricava da `route.json`:

```python
import json
from pathlib import Path

route = json.loads(Path("route.json").read_text(encoding="utf-8"))
Path("regional-roads.geojson").write_text(json.dumps({
    "type": "FeatureCollection",
    "features": [{"type": "Feature", "properties": {"c_largh": 2},
                  "geometry": {"type": "LineString", "coordinates": route["coordinates"]}}],
}), encoding="utf-8")
```

  Con classe 2 ottieni 4,5 m × 1,5 = 6,75 m ovunque. Per tratti diversi, spezza la linea in più
  elementi con classi diverse.
- **Togli o sposta il tratto a 2,8 m** delle righe 138-139: è la stima visiva di Via Bisano e
  sulla tua strada cadrebbe in un punto a caso tra 3.100 e 4.890 m.
- Per larghezze misurate (ortofoto, rotella), il modo più pulito è sostituire il blocco
  120-146 con la lettura di un profilo `[(progressiva, larghezza), ...]`: è una modifica di
  codice da fare a mano.

## 5. Il contesto: case, muri, vigneti

`context-features.json` (facoltativo) è una lista di elementi OSM con questa forma
([context_adapter.py:89-99](../../src/ac_track_exporter/addon/context_adapter.py)):

```json
[{"id": 139013696, "tags": {"building": "yes"}, "coordinates": [[11.08075, 45.49827], [11.08080, 45.49804]]}]
```

Vengono usati gli edifici (`building=*`, anello chiuso, con altezza da `building:levels` o dal
tipo), i muri e le siepi (`barrier=wall|retaining_wall|fence|hedge`) e i vigneti
(`landuse=vineyard`), entro 150 m dalla strada (420 m i vigneti). Le multipoligonali
(relazioni) non sono gestite.

Il repository non ha un comando per scaricarli. Un modo semplice è https://overpass-turbo.eu
con una query come questa (sostituisci `S,W,N,E` con i limiti dell'area, in gradi), poi
*Esporta → dati grezzi* in JSON:

```text
[out:json][timeout:120];
(
  way["building"](S,W,N,E);
  way["barrier"~"^(wall|retaining_wall|fence|hedge)$"](S,W,N,E);
  way["landuse"="vineyard"](S,W,N,E);
);
out geom;
```

e questa conversione (provata su un esempio) produce il file nel formato richiesto:

```python
import json
from pathlib import Path

data = json.loads(Path("contesto.osm.json").read_text(encoding="utf-8"))
features = [{"id": e["id"], "tags": e.get("tags", {}),
             "coordinates": [[g["lon"], g["lat"]] for g in e["geometry"]]}
            for e in data["elements"] if e["type"] == "way" and "geometry" in e]
Path("context-features.json").write_text(json.dumps(features), encoding="utf-8")
```

Come per `osm-fetch`, inviare la query rivela al server l'area che ti interessa. I dati sono
© OpenStreetMap contributors, ODbL: vedi [04-dati-e-fonti.md](04-dati-e-fonti.md).

## 6. Il rilievo Street View e i file di disposizione

La differenza tra "strada con alberi a caso" e "quella strada" sta nel rilievo visivo. Per
Mizzole è stato fatto un giro virtuale su Google Street View fermandosi **ogni 50 m**,
annotando ai due lati asfalto, segnaletica, muri, recinzioni, guardrail, cartelli, alberi. Le
note sono in [docs/references/street-view-full-route.md](../references/street-view-full-route.md)
e [docs/references/sample-section-0-500.md](../references/sample-section-0-500.md): sono un
buon modello da copiare. Le immagini di Street View si **guardano** soltanto, non si copiano
nel progetto né si usano come texture.

Tutte le posizioni sono espresse come **progressiva**: metri planimetrici lungo la linea
centrale dalla partenza, `left`/`right` rispetto al senso di marcia. Per trovare la
progressiva di un punto:

- `build-summary.local.json` ha la chiave `profile` con coppie `[progressiva, quota]`, una
  per campione (un campione ogni ~2 m): l'indice del campione è anche quello usato da
  `render_kn5_views.py --sample`;
- `render_kn5_views.py --aim S:0` scatta una foto guardando la progressiva S: confrontala con
  Street View nello stesso punto ([05-costruire-il-tracciato.md](05-costruire-il-tracciato.md) §10.3).

I file di disposizione sono quattro, in `assets/`, con **nomi fissi** cercati dal codice:

| File | Usato da | Contenuto | Se una riga supera la lunghezza della strada |
|---|---|---|---|
| `mizzole-markings-streetview.json` | [build_real_road.py:264](../../scripts/build_real_road.py), [road_markings.py](../../src/ac_track_exporter/track/road_markings.py) | mezzeria (`dash`, `short_dash`, `solid`, `double`), bordi, zebre, bande trasversali | tagliata alla fine, nessun errore |
| `mizzole-guardrails-streetview.json` | [roadside_adapter.py:23-26](../../src/ac_track_exporter/addon/roadside_adapter.py), solo se esiste `guardrails.json` nella cartella sorgente | tratti di guardrail | **errore** `Invalid surveyed guardrail segment` |
| `mizzole-fences-streetview.json` | [fence_adapter.py:45-59](../../src/ac_track_exporter/addon/fence_adapter.py) | recinzioni (rete verde, pannelli, ferro, legno) | **errore** se l'inizio è oltre la fine |
| `mizzole-furniture-streetview.json` | [furniture_adapter.py](../../src/ac_track_exporter/addon/furniture_adapter.py) (`load_layout`) | cassonetti, cartelli, lampioni, specchi, capitello, lucette `led`, bidoni `fire_barrel`, fumogeni `flare`, cartelloni `sponsor`, ecc.; ogni riga deve dire `source: street_view` o `placed` | **errore** `Furniture row beyond the ... m route`, o se `led`, `sponsor`, `flare` hanno una variante sconosciuta |
| `mizzole-boundaries.json` | [boundary_modules.py](../../src/ac_track_exporter/track/boundary_modules.py) (`expand`) | moduli di confine sui prati aperti; si genera con `scripts/plan_boundaries.py` (tratti in `STRETCHES`, da rimisurare) e si ritocca a mano | **errore** se il modulo è sconosciuto, se `source` non è `placed` o se una parte starebbe a meno di 1,2 m dal bordo |

Il formato completo di ogni file è in [11-file-di-rilievo.md](11-file-di-rilievo.md).
Due strade possibili:

1. **sostituire il contenuto** dei quattro file con il tuo rilievo (sul tuo ramo git). È la
   più semplice; attenzione però al test
   [test_road_markings.py:87-94](../../tests/unit/test_road_markings.py), che controlla il file
   delle strisce (chiavi `centre`, `edge_left`, `edge_right`, `crossings` presenti, tratti
   ordinati entro 7.500 m, almeno qualche striscia): con un file vuoto il test fallisce;
2. **dare un nome nuovo** ai file e cambiare i percorsi nel codice (righe indicate sopra). È
   più pulito se vuoi tenere entrambi i tracciati nello stesso ramo.

Per **non avere** un certo tipo di oggetto: lista vuota `[]` per recinzioni e arredo,
`{"centre": [], "edge_left": [], "edge_right": [], "crossings": []}` per le strisce, nessun
`guardrails.json` nella cartella sorgente per i guardrail.

I guardrail usano il profilo "Guardrail singolo a doppia onda" della libreria
`moduli-bordo-strada.blend` (nella cartella sorgente di Mizzole; vedi
[track-sources/README.md](../../track-sources/README.md)): puoi copiarla nella tua cartella
sorgente così com'è. `guardrails.json` ha lo stesso formato di righe del file Street View.

## 7. Il file di progetto

Crea la cartella sorgente (per esempio `track-sources/mia-strada/`) con:

```text
track-sources/mia-strada/
├── route.json                  (paragrafo 2.3)          obbligatorio
├── dtm/*.asc                   (paragrafo 3)            obbligatorio
├── regional-roads.geojson      (paragrafo 4)            obbligatorio
├── background-20m.asc          (paragrafo 3)            facoltativo
├── context-features.json       (paragrafo 5)            facoltativo
├── guardrails.json             (paragrafo 6)            facoltativo
└── moduli-bordo-strada.blend   (con guardrails.json)    facoltativo
```

e un file di progetto, per esempio `projects/mia-strada.json`:

```json
{
  "source_dir": "../track-sources/mia-strada",
  "output_dir": "../build/mia-strada",
  "slug": "actx_mia_strada",
  "name": "Mia strada"
}
```

Regole (dettagli in [05-costruire-il-tracciato.md](05-costruire-il-tracciato.md) §7): percorsi
relativi alla cartella del file di progetto; `slug` solo minuscole, cifre e `_`; `bump_min_radius_m` (paragrafo 3), `continuous_grade_m`
(tratti da rendere salita o discesa continua dopo la prova in gioco, procedura in
[05-costruire-il-tracciato.md](05-costruire-il-tracciato.md) §15), `forced_grade_m` (discese
o salite che il DTM non vede, §15.5) e `tracks_dir` facoltativi. Prima di pubblicare dati reali nel repository controlla le licenze
([04-dati-e-fonti.md](04-dati-e-fonti.md)); per tenerli privati usa una cartella fuori dal
repository e un file di progetto `*.local.json`.

## 8. Costruire, controllare, installare

Gli stessi comandi del capitolo 05, con il tuo file di progetto:

```powershell
& $blender --background --factory-startup --python-exit-code 2 --python scripts\build_real_road.py -- --project projects\mia-strada.json
```

```powershell
.\.venv\Scripts\python.exe -m ac_track_exporter.cli inspect build\mia-strada\actx_mia_strada\actx_mia_strada.kn5
```

```powershell
& $blender --background build\mia-strada\actx_mia_strada.blend --python-exit-code 2 --python scripts\render_kn5_views.py -- --kn5 build\mia-strada\actx_mia_strada\actx_mia_strada.kn5 --out build\mia-strada\viste --sample 20 500 1000
```

```powershell
.\.venv\Scripts\python.exe -m ac_track_exporter.cli install build\mia-strada\actx_mia_strada --tracks-dir "<cartella AC>\content\tracks" --backup-dir ac_backups
```

e poi lo stesso con `--apply` (e `--overwrite` dalla seconda volta in poi), a gioco chiuso.
Controlli in gioco e criteri di qualità: [10-verifica-e-qualita.md](10-verifica-e-qualita.md).

## 9. Lista di controllo: tutto ciò che è scritto per Mizzole

Legenda della colonna **Effetto se non lo cambi**:

- **ERRORE**: la build si ferma (o si fermerà con alta probabilità);
- **SBAGLIATO**: nessun errore, ma oggetti o valori di Mizzole finiscono sulla tua strada;
- **ETICHETTA**: solo testi, nomi o metadati.

I numeri di riga si riferiscono al codice del 5 dicembre 2026.

### 9.A Dati di ingresso e geografia

| # | Dove | Che cosa c'è | Effetto | Che cosa fare |
|---|---|---|---|---|
| A1 | [build_real_road.py:90-100](../../scripts/build_real_road.py) | sistema di coordinate del DTM: TM meridiano 12°, falso est 3.000.000 m (EPSG:7795, Veneto) | ERRORE (`TerrainError`, coordinate fuori dalle tessere) | adattare al sistema del tuo DTM (paragrafo 3.2) |
| A2 | [build_real_road.py:110-117](../../scripts/build_real_road.py) | fonte delle quote e testo di attribuzione (Regione del Veneto, IODL 2.0) | ETICHETTA (ma è un obbligo di licenza) | scrivere fonte e attribuzione corrette |
| A3 | [build_real_road.py:120-137](../../scripts/build_real_road.py) | `regional-roads.geojson` obbligatorio, attributo `c_largh`, tabella 3,2 / 4,5 / 6,5 / 8,5 m, raggio 15 m, ripiego 4,5 m | ERRORE se manca il file | paragrafo 4 |
| A4 | [build_real_road.py:138-139](../../scripts/build_real_road.py) | larghezza 2,8 m tra 3.100 e 4.890 m (Via Bisano) | SBAGLIATO | togliere o sostituire con i tuoi tratti |
| A5 | [build_real_road.py:145](../../scripts/build_real_road.py) | `width_scale = 1.5` | scelta di guida | decidere se tenerlo |
| A6 | [build_real_road.py:481](../../scripts/build_real_road.py) | `background_source_cell_m: 25` | ETICHETTA | correggere |
| A7 | [horizon_adapter.py:63-69](../../src/ac_track_exporter/addon/horizon_adapter.py) | profilo approssimato oltre il DTM: pianura a ~45 m a sud, colline fino a ~650 m a nord (Lessini e Adige) | SBAGLIATO dove non c'è `background-20m.asc` | adattare il profilo al paesaggio della tua zona, o fornire un DTM di sfondo ampio |
| A8 | [surface_adapter.py:86](../../src/ac_track_exporter/addon/surface_adapter.py) | erba "di collina" sopra 265 m (relativi alla partenza) | SBAGLIATO (colori del terreno) | adattare la soglia |

### 9.B Indici di campione e progressive fisse

| # | Dove | Che cosa c'è | Effetto | Che cosa fare |
|---|---|---|---|---|
| B1 | [roadside_adapter.py:237](../../src/ac_track_exporter/addon/roadside_adapter.py), [258](../../src/ac_track_exporter/addon/roadside_adapter.py), [289](../../src/ac_track_exporter/addon/roadside_adapter.py), [313](../../src/ac_track_exporter/addon/roadside_adapter.py) | trattori ai campioni 995 e 1980, pali della luce 951–1045, cartelli 755, 764, 2759, cipressi 3280 e 3285 (`add_distant_props`) | **ERRORE `IndexError`** se la strada ha meno di 3.286 campioni (~6,57 km); altrimenti SBAGLIATO | svuotare le tuple o metterci i tuoi campioni |
| B2 | [roadside_adapter.py:98-104](../../src/ac_track_exporter/addon/roadside_adapter.py) | `DRYSTONE_WALLS`: cinque muri a secco con progressiva, lato, altezza, distanza | SBAGLIATO | sostituire o svuotare la tupla |
| B3 | [vegetation_adapter.py:37](../../src/ac_track_exporter/addon/vegetation_adapter.py), [41](../../src/ac_track_exporter/addon/vegetation_adapter.py), [45-46](../../src/ac_track_exporter/addon/vegetation_adapter.py) | `OLIVES`, `GROVES` (uliveti a filari), `WOODLAND` (fasce boscate) per tratti di progressiva | SBAGLIATO | ricavarli dal tuo rilievo; anche la specie (ulivi) è tipica di queste colline |
| B4 | [scenery_adapter.py:120](../../src/ac_track_exporter/addon/scenery_adapter.py), [127-129](../../src/ac_track_exporter/addon/scenery_adapter.py), [208-210](../../src/ac_track_exporter/addon/scenery_adapter.py) | densità e forma degli alberi per **indice** di campione (>2450, 850–1600, 1220, 1660–2450) | SBAGLIATO (lieve) | adattare o rendere uniforme |
| B5 | [surface_adapter.py:67-74](../../src/ac_track_exporter/addon/surface_adapter.py) | tipo di asfalto per tratto: paese 0–150 e 3.050–4.950 m, consumato 2.260–3.050, rifatto 6.400–6.790 | SBAGLIATO | adattare al rilievo; `zone(face.index*2)` presuppone un quadrilatero di strada ogni 2 m |
| B6 | [context_adapter.py:222](../../src/ac_track_exporter/addon/context_adapter.py) | muri di sostegno in calcestruzzo alti 2 m tra i campioni 3425 e 3560 | SBAGLIATO | togliere o adattare |
| B7 | [sample_section.py:29-35](../../src/ac_track_exporter/addon/sample_section.py) e [371-442](../../src/ac_track_exporter/addon/sample_section.py) | tratto rifinito 40–520 m: muri del paese di Mizzole, ponte a 118–134 m con parapetti, staccionata, alberi ripari a progressive fisse, bosco a sinistra e frutteto/vigneto a destra della SP35, pali con cavi | SBAGLIATO (muri e parapetti costruiti comunque, se lo spazio è libero) | disattivare la chiamata a [build_real_road.py:343](../../scripts/build_real_road.py) oppure riscrivere le zone per il tuo inizio |
| B8 | [build_real_road.py:150-158](../../scripts/build_real_road.py), [164-193](../../scripts/build_real_road.py) | arrivo 100 m prima della fine; `AC_PIT_0` a 31 m, `AC_START_0` e `AC_HOTLAP_START_0` a 34 m, via del cronometraggio A→B (`AC_AB_START`) a 60 m, arrivo `AC_AB_FINISH` | generico, ma scelto per la piazza di Mizzole | verificare che a quelle distanze ci sia spazio e che la griglia non cada in curva |
| B9 | [mizzole_lighting.py](../../src/ac_track_exporter/track/mizzole_lighting.py) | una luce CSP per ogni lampione, lucetta, bidone e fumogeno del file d'arredo (posizioni dalle mesh); due luci fisse sui portali; otto luci fisse di ripiego se il file non ha lampioni; `[LIGHT_POLLUTION]` di Verona | usate solo con lo slug di Mizzole (C1) | mettere i lampioni nel tuo file d'arredo e cambiare `_GANTRIES` e `LIGHT_POLLUTION`, o lasciare perdere |

### 9.C Oggetti e luoghi di Mizzole – Castagnè

| # | Dove | Che cosa c'è | Effetto | Che cosa fare |
|---|---|---|---|---|
| C1 | [build_real_road.py:412-428](../../scripts/build_real_road.py) | `if cfg["slug"] == "actx_mizzole_castagne"`: scrive `extension/ext_config.ini` da [assets/mizzole-csp.ini](../../assets/mizzole-csp.ini) + luci | con un altro slug **nessuna configurazione CSP** | per avere GrassFX/RainFX: cambiare la condizione (per esempio una chiave `"csp": true` nel progetto, da aggiungere al codice). L'INI elenca materiali generici e va bene anche per altre strade; le luci vanno tolte o riscritte (`night_config`, nome della condizione `ACTX_MIZZOLE_TWILIGHT` a [mizzole_lighting.py:30](../../src/ac_track_exporter/track/mizzole_lighting.py)) |
| C2 | [event_adapter.py:46-98](../../src/ac_track_exporter/addon/event_adapter.py) | facciata del **Bar Sport** con vetrine e insegna "BAR SPORT", muretto e staccionata del cortile, albero d'ombra, tutti accanto al punto di partenza | SBAGLIATO: compaiono sempre | togliere il blocco o sostituirlo con il tuo edificio di partenza |
| C3 | [event_adapter.py:100-184](../../src/ac_track_exporter/addon/event_adapter.py) | portali START e FINISH a scacchi con transenne, freccia e semaforo | generico | tenere o personalizzare |
| C4 | [context_adapter.py:129](../../src/ac_track_exporter/addon/context_adapter.py), [134](../../src/ac_track_exporter/addon/context_adapter.py), [156-202](../../src/ac_track_exporter/addon/context_adapter.py) | la chiesa di Castagnè riconosciuta dall'id OSM `141959185`, facciata orientata con due coordinate fisse (righe 158-159) | innocuo se quell'id non c'è | per una tua chiesa: cambiare id e coordinate |
| C5 | [furniture_adapter.py:292-298](../../src/ac_track_exporter/addon/furniture_adapter.py), [props_atlas.py:15-17](../../src/ac_track_exporter/track/props_atlas.py), [make_roadside_textures.py:262-263](../../scripts/make_roadside_textures.py) | cartelli di località "CASTAGNÈ", "BISANO", fine "MIZZOLE" disegnati nell'atlante `assets/props/roadside_props.png` | SBAGLIATO se il tuo arredo usa `place_sign` | cambiare i testi e rigenerare l'atlante con `make_roadside_textures.py` (in Blender), poi i nomi delle varianti |
| C6 | [roadside_adapter.py:18](../../src/ac_track_exporter/addon/roadside_adapter.py), [45](../../src/ac_track_exporter/addon/roadside_adapter.py) | `guardrails.json` e `moduli-bordo-strada.blend` nella cartella sorgente | ERRORE se c'è il JSON ma non la libreria | paragrafo 6 |
| C7 | file di `assets/` con nome fisso: [build_real_road.py:264](../../scripts/build_real_road.py), [roadside_adapter.py:23-24](../../src/ac_track_exporter/addon/roadside_adapter.py), [fence_adapter.py:46-47](../../src/ac_track_exporter/addon/fence_adapter.py), [furniture_adapter.py:44-45](../../src/ac_track_exporter/addon/furniture_adapter.py) | i quattro rilievi Street View di Mizzole | ERRORE se le righe superano la lunghezza (recinzioni, arredo, guardrail); altrimenti SBAGLIATO | paragrafo 6 |
| C8 | [collision_adapter.py:34-37](../../src/ac_track_exporter/addon/collision_adapter.py), [vegetation_adapter.py:30-32](../../src/ac_track_exporter/addon/vegetation_adapter.py), [219-227](../../src/ac_track_exporter/addon/vegetation_adapter.py), [roadside_adapter.py:133](../../src/ac_track_exporter/addon/roadside_adapter.py), [fence_adapter.py:81](../../src/ac_track_exporter/addon/fence_adapter.py), [furniture_adapter.py:38-40](../../src/ac_track_exporter/addon/furniture_adapter.py) | elenchi di nomi di oggetti che contengono `SCENERY_Mizzole_` (collisioni, ostacoli per l'erba) | innocui | da aggiornare solo se rinomini gli oggetti di C2 |

### 9.D Nomi, metadati, script di controllo

| # | Dove | Che cosa c'è | Effetto | Che cosa fare |
|---|---|---|---|---|
| D1 | [build_real_road.py:381-385](../../scripts/build_real_road.py) | `country = 'Italy'`, `city = 'Mizzole - Castagne, Verona'`, autore `ac_track_exporter`, aggiunta "FIRST PROTOTYPE..." alla descrizione | ETICHETTA (si vede nel gioco) | scrivere i tuoi valori |
| D2 | [build_real_road.py:431](../../scripts/build_real_road.py) | la linea centrale si chiama sempre `mizzole_castagne.centerline.json` | ETICHETTA (funziona, ma il nome inganna) | rinominare, magari `f"{cfg['slug']}.centerline.json"` |
| D3 | [render_horizon_check.py:29](../../scripts/render_horizon_check.py), [render_sample_section.py:76](../../scripts/render_sample_section.py), [scan_sky_holes.py:47](../../scripts/scan_sky_holes.py) | cercano il file con quel nome fisso | funzionano solo finché D2 non cambia | aggiornarli insieme a D2. [render_kn5_views.py](../../scripts/render_kn5_views.py) invece cerca `*.centerline.json` e non va toccato |
| D4 | [make_release.py:3-6](../../scripts/make_release.py) | percorsi d'esempio nella descrizione | ETICHETTA | — |
| D5 | [tests/unit/test_road_markings.py:87-94](../../tests/unit/test_road_markings.py) | verifica il file delle strisce di Mizzole | test fallito se lo svuoti | adattare il test al tuo file |
| D6 | `docs/references/*.md`, `README.md`, `release/LEGGIMI.md` | documentazione di Mizzole | — | scrivere la tua |

Cose che **non** serve cambiare: superfici e grip (`road_surfaces`, [build_real_road.py:403-408](../../scripts/build_real_road.py)),
writer KN5, installatore, sementi dei generatori casuali, texture di `assets/surfaces` e
`assets/vegetation` (CC0 o originali; cambiale solo se il paesaggio è molto diverso).

Un modo rapido per ritrovare i punti dopo un aggiornamento del codice:

```powershell
Select-String -Path scripts\*.py, src\ac_track_exporter\addon\*.py, src\ac_track_exporter\track\*.py -Pattern "mizzole|castagn|bisano|SP35|141959185|3_000_000|DRYSTONE|OLIVES|GROVES|WOODLAND|points\[sample\]"
```

## 10. Ordine di lavoro consigliato

1. Ramo git nuovo; strada piatta con `road` (paragrafo 2.2) e prova in gioco del percorso.
2. `route.json`, DTM convertito, `regional-roads.geojson` (anche fittizio): punti A1, A3, A4.
3. Mettere in sicurezza la build: B1 (se la strada è corta), C2, B7, C7 (file vuoti), D1.
   Prima build completa: deve arrivare fino al riepilogo JSON senza errori.
4. Controlli: `inspect`, riepilogo, viste dal KN5, prova in gioco
   ([10-verifica-e-qualita.md](10-verifica-e-qualita.md)).
5. Rilievo Street View e riempimento dei file di `assets/` un tipo alla volta (strisce, poi
   guardrail, recinzioni, arredo), con una build e qualche vista dopo ciascuno.
6. Vegetazione e asfalto per tratti (B2–B6, A7, A8), luci e CSP (C1, B9).
7. Attribuzioni e licenze ([04-dati-e-fonti.md](04-dati-e-fonti.md)), poi release come nel
   capitolo 05.

Se ti trovi a ripetere spesso queste modifiche, il passo naturale successivo per il progetto
è spostare tutte le voci della lista in un file di configurazione per tracciato: oggi non
esiste, e questo capitolo descrive il codice così com'è.
