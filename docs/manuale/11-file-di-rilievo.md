# 11. File di rilievo

Guardrail, recinzioni, arredo stradale e segnaletica orizzontale non vengono da
OpenStreetMap: li abbiamo **rilevati a vista** percorrendo virtualmente la strada su Google
Street View, un punto ogni 50 m, il 4 e 5 dicembre 2026. Quello che si vede è stato
trascritto in piccoli file JSON, uno per famiglia di oggetti. La build li legge e posa gli
oggetti (vedi [07-scenografia.md](07-scenografia.md)).

Nei file ci sono solo **nostre note**: posizioni, tipi, distanze stimate e una breve
descrizione testuale. Nessuna immagine Street View è copiata nel repository, nel modello o
nelle texture.

## 11.1 Che cosa esiste

| File | Dove | Contenuto | Letto da |
|---|---|---|---|
| `mizzole-guardrails-streetview.json` | [assets/](../../assets/mizzole-guardrails-streetview.json) | 15 tratti di guardrail | [roadside_adapter.py:23](../../src/ac_track_exporter/addon/roadside_adapter.py) |
| `mizzole-fences-streetview.json` | [assets/](../../assets/mizzole-fences-streetview.json) | 35 tratti di recinzione | [fence_adapter.py:50](../../src/ac_track_exporter/addon/fence_adapter.py) |
| `mizzole-furniture-streetview.json` | [assets/](../../assets/mizzole-furniture-streetview.json) | 190 righe: arredo, **cartelli verticali**, lampioni, lucette, bidoni col fuoco, fumogeni e cartelloni degli sponsor | [furniture_adapter.py](../../src/ac_track_exporter/addon/furniture_adapter.py) |
| `mizzole-boundaries.json` | [assets/](../../assets/mizzole-boundaries.json) | 71 moduli di confine sui prati aperti (`source: placed`, non da Street View) | [boundary_modules.py](../../src/ac_track_exporter/track/boundary_modules.py) via [fence_adapter.py](../../src/ac_track_exporter/addon/fence_adapter.py) |
| `mizzole-markings-streetview.json` | [assets/](../../assets/mizzole-markings-streetview.json) | mezzeria, bordi, strisce pedonali, bande | [road_markings.py:132](../../src/ac_track_exporter/track/road_markings.py) via [build_real_road.py:264](../../scripts/build_real_road.py) |
| `guardrails.json` | cartella sorgente del progetto (`track-sources/mizzole-castagne/`, fuori dal repository) | 1 tratto del rilievo di base (1468–1526 m sinistra) | [roadside_adapter.py:18](../../src/ac_track_exporter/addon/roadside_adapter.py) |
| [street-view-full-route.md](../references/street-view-full-route.md) | `docs/references/` | il rilievo leggibile: una riga ogni 400 m e il riepilogo di come è stato applicato | persone |
| [sample-section-0-500.md](../references/sample-section-0-500.md) | `docs/references/` | note del tratto campione 0–500 m | persone |

Due cose che ci si potrebbe aspettare come file **non** lo sono:

- **muri a secco**: i cinque muri sono una tupla nel codice, `DRYSTONE_WALLS` in
  [roadside_adapter.py:98-104](../../src/ac_track_exporter/addon/roadside_adapter.py) (§11.7);
- **siepi**: non c'è rilievo, le genera `vegetation_adapter` dove trova prato vuoto
  ([vegetation_adapter.py:391-466](../../src/ac_track_exporter/addon/vegetation_adapter.py)).

Non esiste un file separato per i cartelli verticali: stanno nel file dell'arredo
(`place_sign`, `warning_sign`, `direction_sign`, `pedestrian_sign`, `chevron`).

## 11.2 Concetti comuni

### La stazione

Ogni posizione è una **stazione**: metri misurati lungo la linea d'asse della strada,
**in pianta** (senza contare la salita), da 0 alla partenza di Mizzole fino a **7368,5 m**
all'arrivo di Castagnè. È la stessa ascissa che usano tutti gli adapter (`Route.arc` in
[fence_adapter.py:96-98](../../src/ac_track_exporter/addon/fence_adapter.py)).

Attenzione a non confonderla con `length_m` di `mizzole_castagne.centerline.json` e di
`build-summary.local.json`, che vale 7386,5 m perché include la pendenza. I controlli dei
file di rilievo usano la lunghezza in pianta.

Le stazioni dipendono dalla linea d'asse: se cambia il percorso OSM, lo smussamento o il
passo di campionamento (2 m, vedi [05-costruire-il-tracciato.md](05-costruire-il-tracciato.md)),
tutte le stazioni si spostano e il rilievo va ricontrollato.

### Il lato

`"left"` e `"right"` sono sinistra e destra **nel senso di marcia**, da Mizzole verso
Castagnè. Nel codice diventano `+1` e `-1`. Nella segnaletica il lato è implicito nel
nome della chiave (`edge_left`, `edge_right`).

### La distanza dal bordo

`gap_m` è la distanza dal **bordo della carreggiata modellata** al punto dell'oggetto. La
carreggiata modellata è più larga di quella reale (larghezze stimate per classe e
moltiplicate per 1,5, [build_real_road.py:145](../../scripts/build_real_road.py)). In
pratica: una rete che su Street View sta "a filo d'asfalto" va scritta con 0,5–0,7 m, non
con 0, altrimenti finisce sulla banchina fisica (0,6 m).

### Il campo `reference`

Testo libero, ignorato dal codice. Per convenzione: data delle immagini, stazione del punto
di osservazione e che cosa si vede, per esempio `"apr 2026 a 950: due armadietti bianchi al
passo carraio"`. Serve a chi ricontrolla.

### Formato

JSON standard in UTF-8: niente commenti, niente virgole finali. I numeri vanno scritti come
numeri (`930`, non `"930"`). L'ordine delle righe non conta per la build; per la
segnaletica i test chiedono invece intervalli in ordine e non sovrapposti (§11.6).

## 11.3 Guardrail

```json
{"start_m": 660, "end_m": 730, "side": "right", "profile": "Guardrail singolo a doppia onda",
 "reference": "Street View apr 2026 a 650-720: guardrail a destra sulla curva del ponte, delineatore a 690."}
```

| Campo | Obbligatorio | Significato |
|---|---|---|
| `start_m`, `end_m` | sì | inizio e fine del tratto, in stazioni |
| `side` | sì | `"left"` o `"right"` |
| `profile` | sì | nome di un oggetto nella libreria `moduli-bordo-strada.blend` della cartella sorgente; oggi tutte le righe usano `"Guardrail singolo a doppia onda"` |
| `reference` | no | nota libera |

Non c'è un campo di distanza: il guardrail sta sempre a 0,92 m oltre il bordo
([roadside_adapter.py:39](../../src/ac_track_exporter/addon/roadside_adapter.py)) e viene
diviso in moduli di circa 2 m.

Controlli ([roadside_adapter.py:46-47, 63-64, 80-81](../../src/ac_track_exporter/addon/roadside_adapter.py)),
tutti bloccanti (`ValueError`, la build si ferma):

- `0 <= start_m < end_m <= lunghezza` e `side` valido, altrimenti
  `Invalid surveyed guardrail segment`. A differenza delle recinzioni, **la fine non può
  superare l'arrivo**;
- profilo assente dalla libreria: `Guardrail library is missing a requested profile`;
- un vertice fuori dal terreno: `Surveyed guardrail falls outside the terrain`.

Importante: i guardrail di `assets/` vengono aggiunti a quelli di `guardrails.json` della
cartella sorgente. Se quel file non esiste, `place_guardrails` esce subito
([roadside_adapter.py:18-20](../../src/ac_track_exporter/addon/roadside_adapter.py)) e
**nessun** guardrail viene posato, nemmeno quelli di `assets/`.

## 11.4 Recinzioni

```json
{"start_m": 4840, "end_m": 4868, "side": "right", "type": "bars_iron", "gap_m": 1.0, "height_m": 1.1, "base_m": 0.5,
 "reference": "ago 2023 a 4850 (Pian di Castagne): ringhiera scura su muretto davanti alle case"}
```

| Campo | Obbligatorio | Default | Significato |
|---|---|---|---|
| `start_m`, `end_m` | sì | — | inizio e fine; la fine può superare l'arrivo (viene tagliata a lunghezza − 0,5 m) |
| `side` | sì | — | `"left"` o `"right"` |
| `type` | sì | — | `mesh_green`, `panel_green`, `bars_iron`, `wood_rail`, `wood_wire` |
| `gap_m` | sì | — | distanza dal bordo carreggiata, m |
| `height_m` | no | altezza nominale del tipo (1,5 / 1,5 / 1,2 / 1,1 / 1,25 m) | altezza della recinzione sopra il suolo o il muretto |
| `base_m` | no | 0 | altezza del muretto in cemento sotto la recinzione (spesso 25 cm) |
| `lift_m` | no | 0 | sollevamento senza muretto, per esempio sopra un muro a secco |
| `reference` | no | — | nota libera |

Tipi validi da `FENCE_TYPES` ([fence_adapter.py:36-42](../../src/ac_track_exporter/addon/fence_adapter.py)):

| `type` | Che cosa si vede su Street View |
|---|---|
| `mesh_green` | rete romboidale verde plastificata su paletti a T; anche reti alte (parapalloni da 6 m: `height_m: 6.0`) |
| `panel_green` | pannelli elettrosaldati verdi rigidi, spesso su muretto |
| `bars_iron` | ringhiera a sbarre verticali con punte, scura; quasi sempre con `base_m` |
| `wood_rail` | staccionata in legno a due traverse |
| `wood_wire` | paletti di legno con fili |

Con `mesh_green` e `panel_green` un'altezza maggiore ripete la texture in verticale (più
maglie); con gli altri tipi la texture viene allungata.

Controlli in `load_layout` ([fence_adapter.py:50-59](../../src/ac_track_exporter/addon/fence_adapter.py)):

| Errore | Causa |
|---|---|
| `Invalid fence row …` | `type` sconosciuto o `side` diverso da `left`/`right` |
| `Invalid fence stations …` | `start_m` negativa oppure `start_m >= end_m` |
| `Fence row starts beyond the 7369 m route …` | `start_m` oltre l'arrivo |
| `KeyError: 'gap_m'` | campo obbligatorio mancante (scatta durante la posa) |

Non è un errore, ma conviene saperlo: un palo che cade su un altro tratto di strada
(tornanti) o entro 0,6 m da una casa o dalle strutture di partenza e arrivo viene saltato
insieme alle campate vicine. Il conteggio finisce in `spans_skipped` nelle statistiche
(2 nella build attuale). Se manca `assets/props/fence_mesh_green.png`, l'intero file viene
ignorato senza errore.

## 11.5 Arredo stradale e cartelli

```json
{"kind": "cabinet", "station_m": 944, "side": "left", "gap_m": 1.5, "variant": "white", "source": "street_view", "reference": "a 950: due armadietti bianchi al passo carraio"}
{"kind": "dumpster", "station_m": 1895, "side": "left", "gap_m": 3.0, "source": "placed", "reference": "in fondo alla piazzola in ghiaia 1885-1915"}
```

| Campo | Obbligatorio | Default | Significato |
|---|---|---|---|
| `kind` | sì | — | uno dei 19 tipi sotto |
| `station_m` | sì | — | stazione del centro dell'oggetto |
| `side` | sì | — | `"left"` o `"right"` |
| `gap_m` | no | 1,5 | distanza dal bordo carreggiata al punto d'appoggio |
| `variant` | dipende dal tipo | `""` | vedi tabella |
| `source` | sì | — | `"street_view"` se visto, `"placed"` se aggiunto dove simili oggetti hanno senso (piazzole, passi carrai, ingressi dei borghi, sotto le luci CSP) |
| `reference` | no | — | nota libera |

Tipi (`KINDS`, [furniture_adapter.py:35-36](../../src/ac_track_exporter/addon/furniture_adapter.py))
e varianti ([furniture_adapter.py:256-346](../../src/ac_track_exporter/addon/furniture_adapter.py)):

| `kind` | Oggetto | `variant` |
|---|---|---|
| `dumpster` | cassonetto a carico laterale | — |
| `glass_bell` | campana del vetro | — |
| `bins` | fino a quattro bidoni porta a porta | colori separati da virgola, nomi dei campioni dell'atlante (`bin_grey`, `yellow`, `blue`, `brown`, …); vuoto = grigio, giallo, blu, marrone |
| `pole_bin` | cestino su palo | — |
| `bench` | panchina di legno | — |
| `mirror` | specchio parabolico | — |
| `place_sign` | cartello di località su due pali | **obbligatoria**: `castagne`, `bisano` o `mizzole_end` |
| `warning_sign` | triangolo di pericolo | `generic`; vuoto = curva, specchiata secondo il verso della curva |
| `direction_sign` | cartello blu di direzione | `small`; `reverse` = visto dal retro |
| `pedestrian_sign` | attraversamento pedonale | — |
| `chevron` | delineatore di curva 60 × 60 cm | — (la freccia punta da sola verso l'interno della curva) |
| `cabinet` | armadio tecnico | `white`; vuoto = grigio |
| `meter_box` | cassetta contatore su palo | — |
| `shrine` | capitello votivo | — |
| `lamp` | lampione di 8 m con luce CSP | sporgenza del braccio in metri (`"0.9"` o `0.9`); vuoto = 0,7 |
| `led` | lucetta degli organizzatori su paletto da 1 m, con luce CSP | **obbligatoria**: `red` (esterno curva, lampeggia) o `green` (interno, fissa) |
| `fire_barrel` | bidone col fuoco dei tifosi (fuoco `Particles_Bonfire` di CSP) | — |
| `flare` | fumogeno dei tifosi: **nessuna mesh**, solo il fumo di CSP (`Particles_Flare`) | **obbligatoria**: `red`, `pink`, `yellow`, `green`, `blue` |
| `sponsor` | cartellone di uno sponsor | **obbligatoria**: `md_banner`, `sempre_se` (striscioni 2,6 × 1,3 m) o `md_logo` (cartello 0,9 m su palo) |

`reverse` inverte di 180° l'orientamento dei pannelli e dei triangoli di qualunque tipo
(nessuna riga lo usa tranne il cartello di direzione a 5505 m).

Controlli in `load_layout` ([furniture_adapter.py:48-57](../../src/ac_track_exporter/addon/furniture_adapter.py)):

| Errore | Causa |
|---|---|
| `Invalid furniture row …` | `kind` sconosciuto o `side` non valido |
| `Marker light without colour …`, `Sponsor must be one of …`, `Flare colour must be one of …` | `variant` mancante o sconosciuta per `led`, `sponsor`, `flare` |
| `Furniture row without source …` | `source` mancante o diverso da `street_view` / `placed` |
| `Furniture row beyond the 7369 m route …` | `station_m` fuori da `[0, lunghezza − 1)`, cioè oltre 7367,5 m |

Alcuni errori scattano solo durante la posa, con un messaggio meno chiaro:
`place_sign` senza variante valida (`KeyError`), un colore di `bins` che non è un campione
dell'atlante (`KeyError`), una `variant` non numerica per `lamp` (`ValueError`).

Durante la posa un oggetto troppo vicino a un altro tratto di strada o a un ostacolo (case,
muri, recinzioni, strutture dell'evento) viene spostato di 0,8 o 1,6 m verso l'esterno; se
non c'è posto viene **saltato senza fermare la build** e annotato come `kind@stazione+lato`
(per esempio `bench@7356L`) nella lista `skipped`. Le panchine di piazza Marconi sono un
esempio del controllo sulla lunghezza: una panchina rilevata a 7383 m, oltre la fine del
percorso, veniva scartata senza avviso; è stata spostata a 7356 m e da allora una riga fuori
percorso ferma la build
([2026-12-04-surfaces-olives-walls.md](../test-reports/2026-12-04-surfaces-olives-walls.md)).

## 11.6 Segnaletica orizzontale

Questo file non è una lista ma un oggetto con più chiavi:

```json
{
  "source": "Street View, giro del 5 dicembre 2026 ogni 50 m (...)",
  "line_width_m": 0.12,
  "edge_inset_m": 0.15,
  "centre": [[150, 200, "dash"], [200, 300, "solid"], [540, 610, "double"], "..."],
  "edge_left": [[152, 940, "solid"], [940, 965, "dash"], "..."],
  "edge_right": [[152, 1040, "solid"], [1040, 1065, "dash"], "..."],
  "crossings": [{"station_m": 1122, "length_m": 3.0, "reference": "apr 2026 a 1100: strisce pedonali vicino alle case"}],
  "transverse_bars": [{"start_m": 6904, "spacing_m": [4.0, 3.5, 3.0, 2.5], "depth_m": 0.5,
                       "reference": "apr 2026 a 6900: bande bianche trasversali prima di Castagne"}]
}
```

(I `"..."` qui indicano righe omesse: nel file vero non ci sono.)

| Chiave | Default | Significato |
|---|---|---|
| `source` | — | nota libera sul rilievo |
| `line_width_m` | 0,12 | larghezza di mezzeria e bordi |
| `edge_inset_m` | 0,15 | distanza dei bordi dal bordo carreggiata, verso l'interno |
| `centre` | `[]` | terne `[inizio, fine, tipo]`; tipo `dash` (4,5 m pieno + 7,5 m vuoto), `short_dash` (3 + 4,5 m), `solid`, `double` |
| `edge_left`, `edge_right` | `[]` | terne `[inizio, fine, tipo]`; tipo `solid` o `dash` (1,5 + 1,5 m, davanti agli sbocchi laterali) |
| `crossings` | `[]` | strisce pedonali: `station_m` (centro), `length_m` (default 3 m, misurata lungo la strada) |
| `transverse_bars` | `[]` | bande trasversali: la prima a `start_m`, le altre dopo ciascuna distanza di `spacing_m`; `depth_m` (default 0,5) è lo spessore lungo la strada |

Dove un intervallo manca, non c'è linea: per esempio la mezzeria 2630–2780 m (cancellata
sulla strada reale) e tutta Via Bisano (3060–4950 m). Le strisce pedonali bucano
automaticamente mezzeria e bordi 1 m prima e dopo; non serve spezzare gli intervalli a mano.
Il gruppo di bande dell'esempio produce cinque bande a 6904, 6908, 6911,5, 6914,5 e
6917 m.

Controlli ([road_markings.py:141-158](../../src/ac_track_exporter/track/road_markings.py)):

- tipo non ammesso o intervallo con `inizio < 0` o `inizio >= fine`: `ValueError`
  (`Invalid centre-line range …` o `Invalid edge-line range …`);
- una fine oltre l'arrivo viene tagliata alla lunghezza del percorso;
- `crossings` e `transverse_bars` **non sono controllati**: una stazione fuori percorso
  viene schiacciata sull'ultimo tratto. Ricontrollare a vista.

Il test `test_survey_file_is_consistent`
([test_road_markings.py:87](../../tests/unit/test_road_markings.py)) aggiunge due regole:
in ogni lista gli intervalli devono essere in ordine e non sovrapposti, e nessuna fine può
superare 7500 m (limite scritto per Mizzole).

## 11.7 Muri a secco: la tupla nel codice

```python
DRYSTONE_WALLS = (
    (1298.0, 1360.0, -1, 1.8, 0.7),   # inizio, fine, lato (+1 sx, -1 dx), altezza, distanza dal bordo
    ...
)
```

Stesse unità dei file JSON, ma il lato è numerico. Nessun controllo di validità: un muro
fuori percorso semplicemente non viene costruito. Il riepilogo leggibile dei cinque muri è
in [street-view-full-route.md](../references/street-view-full-route.md) e in
[07-scenografia.md](07-scenografia.md). Spostarla in un file `assets/…-walls-streetview.json`
sarebbe coerente con gli altri rilievi; oggi non è fatto.

## 11.8 Metodo: dall'immagine alla riga

Il rilievo di dicembre 2026 è stato fatto così:

1. **Punti ogni 50 m.** Per ogni stazione multipla di 50 m si calcola il punto della linea
   d'asse e lo si apre in Street View guardando nella direzione di marcia. Lo script qui
   sotto (non incluso nel repository) stampa le coordinate; vale per qualunque tracciato
   costruito con questo progetto.
2. **Una passata per lato.** In ogni punto si guarda prima a sinistra e poi a destra e si
   annota che cosa c'è: tipo di recinzione, guardrail, muri, cartelli, arredo, tipo di
   mezzeria e bordi. Si annota anche la **data delle immagini**, perché lungo il percorso
   si alternano riprese del 2023, 2024 e 2026.
3. **Inizio e fine.** Un oggetto visto "da 650 a 720" si scrive con le stazioni dei punti
   in cui compare e sparisce. Per affinare si avanza di qualche passo in Street View e si
   usano i riferimenti a terra: una tratteggiata extraurbana ripete ogni 12 m (4,5 + 7,5),
   una campata di rete misura ~2,5 m. La precisione ottenuta è di
   qualche metro dove ci sono riferimenti, 10–25 m altrimenti (stima, **da verificare**
   caso per caso).
4. **Distanza e altezza.** Si stimano a occhio rispetto alla carreggiata, alle auto
   (~1,5 m d'altezza) e ai pali, e si scrivono arrotondate (0,5 / 1 / 1,5 / 2 / 3 … m). La
   distanza va poi corretta per la carreggiata modellata più larga (§11.2).
5. **Trascrizione.** La riga va nel JSON, con un `reference` del tipo `"apr 2026 a 4850:
   …"`, e il riassunto nella tabella di [street-view-full-route.md](../references/street-view-full-route.md).
6. **Aggiunte motivate.** Gli oggetti messi dove non si vedono ma sono plausibili
   (piazzole, ingressi dei borghi, lampioni sotto le luci notturne di CSP) hanno
   `"source": "placed"` e si posano almeno a 1,5 m dal bordo, mai all'esterno di una curva.

Script per passare da stazioni a coordinate e viceversa. Si esegue dalla radice del
repository con l'interprete del progetto, dopo una build che ha prodotto la linea d'asse:

```python
# stazioni.py: uso  .venv\Scripts\python.exe stazioni.py <centerline.json>
import bisect, math, sys
from ac_track_exporter.geo.centerline import Centerline
from ac_track_exporter.geo.projection import LocalFrame

cl = Centerline.load(sys.argv[1])
frame = LocalFrame(cl.origin_lat, cl.origin_lon)
pts = cl.points
arc = [0.0]
for a, b in zip(pts, pts[1:]):
    arc.append(arc[-1] + math.dist(a[:2], b[:2]))     # metri in pianta
print(f"lunghezza in pianta: {arc[-1]:.1f} m")
for s in range(0, int(arc[-1]) + 1, 50):               # un punto ogni 50 m
    i = min(len(arc) - 2, bisect.bisect_right(arc, s) - 1)
    t = (s - arc[i]) / (arc[i + 1] - arc[i])
    x = pts[i][0] + t * (pts[i + 1][0] - pts[i][0])
    y = pts[i][1] + t * (pts[i + 1][1] - pts[i][1])
    lat, lon = frame.to_latlon(x, y)
    print(f"{s:5d} m  {lat:.6f},{lon:.6f}")

def stazione(lat: float, lon: float) -> float:
    """Stazione del campione più vicino a un punto visto sulla mappa (precisione ~2 m)."""
    x, y = frame.to_local(lat, lon)
    k = min(range(len(pts)), key=lambda j: math.dist((x, y), pts[j][:2]))
    return arc[k]
```

In PowerShell: `$env:PYTHONPATH = "src"` prima di lanciarlo. La linea d'asse di Mizzole è
`build\mizzole-castagne\campione\mizzole_castagne.centerline.json`. Lo script è stato
provato su quel file: lunghezza 7368,5 m. Le coordinate stampate sono quelle di una strada
pubblica, non dati personali; non vanno comunque messe nei file di rilievo, dove bastano le
stazioni.

## 11.9 Modificare un file e ricostruire

1. Modificare il JSON in un editor che mostri gli errori di sintassi. Controllo veloce:
   `.venv\Scripts\python.exe -m json.tool assets\mizzole-fences-streetview.json > $null`.
2. Per la segnaletica: `.venv\Scripts\python.exe -m pytest tests\unit\test_road_markings.py`.
3. Ricostruire: `.\windows.ps1 BuildRealRoad`, che lancia Blender con
   `scripts/build_real_road.py` e il progetto `build/mizzole-castagne/project.local.json`
   (vedi [05-costruire-il-tracciato.md](05-costruire-il-tracciato.md)).
4. Leggere nella console le righe `Road markings: …`, `Fences: …`, `Furniture: …`, e in
   `build-summary.local.json` la sezione `roadside`: `fences.spans_skipped`,
   `furniture.skipped`, `furniture.moved`, numero di guardrail (`segments`, `modules`).
   Una riga sbagliata ferma la build con uno dei messaggi elencati sopra.
5. Guardare il risultato: le viste ricostruite dal KN5 (vedi
   [10-verifica-e-qualita.md](10-verifica-e-qualita.md)) e, in gioco, uno screenshot nel
   punto modificato.
6. Installare in Assetto Corsa come descritto in
   [09-formato-kn5-e-pacchetto-ac.md](09-formato-kn5-e-pacchetto-ac.md).

Ogni modifica al rilievo va riportata anche in
[street-view-full-route.md](../references/street-view-full-route.md) e nel `CHANGELOG.md`,
così documento leggibile e file restano allineati.

## 11.10 Scrivere i rilievi per un altro tracciato

- **Prima la linea d'asse, poi il rilievo.** Le stazioni hanno senso solo per una linea
  d'asse definitiva. Generare la lista dei punti ogni 50 m con lo script di §11.8.
- **I nomi dei file sono scritti nel codice.** Si possono riusare i nomi
  `mizzole-*-streetview.json` (fuorviante) oppure cambiarli in
  [build_real_road.py:264](../../scripts/build_real_road.py),
  [fence_adapter.py:46-47](../../src/ac_track_exporter/addon/fence_adapter.py),
  [furniture_adapter.py:44-45](../../src/ac_track_exporter/addon/furniture_adapter.py) e
  [roadside_adapter.py:23-24](../../src/ac_track_exporter/addon/roadside_adapter.py). I file
  vengono cercati nella cartella `assets/` del repository, non nella cartella sorgente del
  progetto. Meglio sarebbe metterli nel file di progetto; vedi
  [06-replicare-un-altro-tracciato.md](06-replicare-un-altro-tracciato.md).
- **Guardrail**: servono anche `guardrails.json` (anche con una lista vuota `[]`) e la
  libreria `moduli-bordo-strada.blend` con un oggetto per ogni `profile`, nella cartella
  sorgente del progetto.
- **Cartelli di località**: le varianti `castagne`, `bisano`, `mizzole_end` sono regioni
  dell'atlante con il nome già disegnato. Per altri nomi vanno aggiunte regioni in
  [props_atlas.py](../../src/ac_track_exporter/track/props_atlas.py), il disegno in
  [make_roadside_textures.py](../../scripts/make_roadside_textures.py) e la voce nella
  tabella di [furniture_adapter.py:293-294](../../src/ac_track_exporter/addon/furniture_adapter.py).
- **Test della segnaletica**: il limite di 7500 m in
  [test_road_markings.py:91](../../tests/unit/test_road_markings.py) va adattato alla nuova
  lunghezza.
- **Muri a secco**: riscrivere `DRYSTONE_WALLS`.
- **Licenze e privacy**: nei file solo note proprie (posizioni, tipi, misure stimate).
  Niente immagini, niente testo copiato da terzi, niente dati di persone (targhe, nomi
  sui campanelli). Street View è un riferimento visivo da consultare, non una fonte da
  ridistribuire (vedi [04-dati-e-fonti.md](04-dati-e-fonti.md)).
