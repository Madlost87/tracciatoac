# 1. Panoramica

![Via della Torre a 6,4 km: bosco, guardrail, delineatore di curva (vista ricostruita dal KN5)](img/anteprima-via-della-torre.jpg)

Questo manuale racconta un progetto nato per guidare in **Assetto Corsa** (PC, con
Custom Shaders Patch) una strada vera delle colline a est di Verona: da **Mizzole** a
**Castagnè**, passando per la SP35, Via Bisano, Pian di Castagnè e Via della Torre. Il
tracciato è "da punto a punto" (A → B), come una cronoscalata, ed è costruito da dati
aperti, non da una scansione fotografica.

Le immagini di questo manuale sono render della geometria **riletta dal file KN5** che
riceve il gioco (script `scripts/render_kn5_views.py`), non screenshot del gioco e non
foto del luogo.

## 1.1 Che cosa contiene il progetto

Il repository (pubblicazione prevista su `github.com/Madlost87/tracciatoac`) offre tre
cose distinte, pensate per tre tipi di lettore:

| # | Consegna | Per chi | Dove |
|---|---|---|---|
| 1 | **Il tracciato pronto** da installare in Assetto Corsa | chi vuole solo guidare | `release/actx_mizzole_castagne.zip`, istruzioni in [release/LEGGIMI.md](../../release/LEGGIMI.md) |
| 2 | **Il progetto Blender** da cui il tracciato è esportato, con le texture incorporate | chi vuole guardare o ritoccare la scena | `release/blender/actx_mizzole_castagne.blend.zip`, vedi [08-progetto-blender.md](08-progetto-blender.md) |
| 3 | **Lo strumento e il manuale**: il pacchetto Python `ac_track_exporter` (licenza GPL-3.0-or-later), gli script di build e questa documentazione | chi vuole ricostruire il tracciato o farne un altro | `src/`, `scripts/`, `docs/`; dati di ingresso in `track-sources/mizzole-castagne/`, progetto d'esempio in `projects/mizzole-castagne.json` |

Lo strumento fa tre cose che di solito richiedono programmi diversi:

- costruisce **strada, terreno e scenografia** a partire da dati reali (OpenStreetMap per
  il percorso, DTM LiDAR della Regione del Veneto per le quote, rilievo visivo per gli
  oggetti a bordo strada);
- usa **Blender 4.5 LTS** come "contenitore" della geometria (la scena si costruisce da
  riga di comando, senza toccare l'interfaccia);
- scrive il file **KN5** del gioco con un writer in **Python puro**, senza passare da
  ksEditor (decisione in [ADR 0001](../decisions/0001-native-kn5-writer.md)).

L'ingresso al repository è il [README](../../README.md).

## 1.2 Il percorso

Le distanze sono **metri planimetrici dalla partenza** ("stazioni"): è lo stesso
riferimento usato da tutti i file di rilievo e dal capitolo
[11-file-di-rilievo.md](11-file-di-rilievo.md). Le posizioni sono quelle delle note di
rilievo in [docs/references/street-view-full-route.md](../references/street-view-full-route.md)
e [docs/references/sample-section-0-500.md](../references/sample-section-0-500.md); i
confini tra un tratto e l'altro sono arrotondati.

| Tratto | Stazioni (circa) | Com'è la strada | Punti di riferimento |
|---|---|---|---|
| **Mizzole** | 0–150 m | stradina di paese, asfalto scuro e consumato, nessuna striscia | scuola con muro bianco e ringhiera, zona del bar, muri in sasso, ponticello con parapetti (~120–135 m) |
| **SP35** | 150–3060 m | provinciale con bordi bianchi e mezzeria (tratteggiata, continua o doppia secondo il tratto) | curva sul ponte con guardrail (650–730 m), strisce pedonali a 1122 m, **tornante** con muro di sostegno a secco (1255–1360 m), terrazze di ulivi, vigneti, fasce di bosco |
| **Via Bisano** | 3060–4950 m | strada molto stretta, asfalto scuro e rappezzato, **nessuna segnaletica** | muro di sostegno alto subito dopo l'incrocio (3095–3290 m), case a filo strada (~3700 m), galleria di alberi (~4100 m), siepi alte |
| **Pian di Castagnè** | ~4870–4990 m | tratto di borgo | case con muri in sasso, ringhiere su muretto, capitello votivo (4884 m), specchio parabolico (4905 m) |
| **Via della Torre** | ~5000–7250 m | bordi bianchi, mezzeria solo a tratti | incrocio con zebrature (~5300 m), rete parapalloni (5240–5320 m), guardrail a valle (5660–6920 m), bosco a monte, cipressi, cartello CASTAGNÈ (6940 m) |
| **Castagnè** | 7250–7368 m | arrivo in paese | muro in sasso, strisce pedonali (7326 m), piazza con chiesa e campanile |

L'allestimento di gara è una scelta scenica, non qualcosa che esiste sul posto: comparsa
dell'auto a ~33–35 m, linea di START a ~61 m, FINISH a ~7270 m, poi circa 98 m di strada
per rallentare ([ADR 0014](../decisions/0014-real-road-joins-and-event.md),
[rapporto del 4 dicembre](../test-reports/2026-12-04-real-road-static-checks.md)).

![Le ultime curve di Via della Torre verso Castagnè](img/curva-castagne.jpg)

## 1.3 I numeri

| Voce | Valore | Fonte |
|---|---|---|
| Lunghezza della linea centrale, in pianta | **7.368,5 m** | calcolata dai 3.701 punti di `mizzole_castagne.centerline.json` (uno ogni 2 m) |
| Lunghezza seguendo la pendenza | 7.386,5 m (in gioco: "7387") | `length_m` del JSON e `ui/ui_track.json` |
| Quota alla partenza / all'arrivo | **88,2 m / 439,5 m** s.l.m. | log di build (`Elevation: 88.2 -> 439.5 m`) |
| Quota minima / massima | 86,0 m / 441,7 m | riepilogo di build |
| Dislivello partenza–arrivo | ~351 m | differenza delle due quote |
| Pendenze massime (brevi tratti) | +20,9 % / −17,3 % | riepilogo di build, misurate su 2 m; su 100 m +17,3 % / −9,9 %. Le 12 buche del LiDAR sono corrette solo dove stanno ([03-architettura.md](03-architettura.md)) |
| Larghezza dell'asfalto | 4,2–9,75 m (stima ×1,5, vedi limiti) | riepilogo di build, `scripts/build_real_road.py` |
| Triangoli nel KN5 | **472.140** | [rapporto del 5 dicembre](../test-reports/2026-12-04-surfaces-olives-walls.md) |
| Dimensione del KN5 | **98.197.732 byte** (~98 MB; texture PNG incorporate) | build di rilascio |
| Progetto Blender | 212 oggetti, 206 mesh, 68 materiali, 62 immagini incorporate (64 nella build locale, 2 orfane) | `.blend` di rilascio |
| Rilievo Street View | 15 tratti di guardrail, 35 tratti di recinzione, 74 elementi di arredo (190 righe con luci, evento e sponsor aggiunti), 52 tratti di segnaletica orizzontale | righe dei JSON in `assets/mizzole-*-streetview.json` |
| Test automatici | 212 passati, 1 saltato | pytest |

Per la segnaletica il conteggio è la somma delle liste del file
`assets/mizzole-markings-streetview.json`: 35 tratti di mezzeria, 10 di bordo sinistro, 4
di bordo destro, 2 attraversamenti pedonali e 1 gruppo di bande trasversali (5 bande).

I file sotto `build/` (log e riepiloghi) sono locali e non vengono pubblicati: i numeri
sono riportati qui proprio per questo.

## 1.4 Che cosa trovi in gioco

Il dettaglio di ogni elemento è nel capitolo [07-scenografia.md](07-scenografia.md); qui
l'elenco.

| Elemento | In breve |
|---|---|
| **Superfici** | asfalto in quattro varianti per zona (borghi e Via Bisano scuri e rappezzati, SP35 e Via della Torre grigio chiaro, un tratto consumato e uno riasfaltato); banchina in ghiaia (`VERGE`, grip 0,88); prato (`GRASS`, grip 0,74, senza "effetto sabbia"); asfalto `ROAD` 0,98 ([ADR 0015](../decisions/0015-grip-and-collisions.md)) |
| **Terreno** | DTM LiDAR 5 m vicino alla strada, DTM 25 m sullo sfondo, "orizzonte" chiuso fino a ~11 km perché non si veda il cielo sotto le colline |
| **Vegetazione** | sagome incrociate a X ("impostor") ricavate da modelli CC0 di Poly Haven: ~1.060 ulivi in filari, latifoglie, boschetti tra i campi, boschi di sfondo, siepi, cespugli, erba alta in banchina, vigneti |
| **Muri** | muri a secco rilevati a 1,3, 1,7, 3,1, 4,9 e 7,3 km; muri in sasso e intonacati nel paese di partenza; edifici semplificati dalle impronte OSM |
| **Guardrail** | 15 tratti a doppia onda, posizionati dal rilievo |
| **Recinzioni** | 35 tratti, ~2,5 km, quattro tipi: rete romboidale verde, pannelli elettrosaldati, ringhiera a sbarre (spesso su muretto), staccionata o paletti con fili; in più dieci moduli di confine (muri con edera, aiuole, lauro, pali di vigneto, staccionate, rovi, paracarri…) su ~2,5 km di prati aperti |
| **Arredo stradale** | lampioni, delineatori di curva, cartelli di località, pericolo e direzione, cassonetti, campane del vetro, bidoni, cestini, panchine, armadi tecnici, specchio parabolico, capitello votivo; per l'evento lucette LED nelle curve pericolose, bidoni col fuoco e fumogeni dei tifosi, 16 cartelloni degli sponsor (190 righe in tutto) |
| **Segnaletica orizzontale** | mezzeria e bordi tratto per tratto come nelle foto, due attraversamenti pedonali, bande trasversali prima di Castagnè; Via Bisano senza strisce, come nella realtà |
| **Collisioni** | una mesh invisibile (`1WALL_proxy`) per guardrail, muri, facciate, recinzioni vicine, tronchi, cassonetti e armadi; paletti per i lampioni |
| **CSP** | `extension/ext_config.ini` con erba GrassFX, pioggia RainFX (asfalto bagnato in modo uniforme, niente pozzanghere; superfici naturali sempre opache), una luce per ognuno dei 79 lampioni accesa al crepuscolo, fuochi e fumogeni, bagliore di Verona nel cielo notturno; `geotags` in `ui_track.json` per sole e luna |

![Strisce pedonali a 1122 m sulla SP35, con guardrail, delineatore e cartello di pericolo](img/strisce-1122m.jpg)

## 1.5 Stato attuale e limiti noti

Il tracciato è **installato e provato in gioco dal proprietario del progetto**, in VR,
con CSP 0.2.7 e il meteo Sol. Restano questi limiti, quasi tutti dichiarati anche in
[release/LEGGIMI.md](../../release/LEGGIMI.md):

| Limite | Dettaglio |
|---|---|
| Nessuna linea per l'IA | manca `ai/fast_lane.ai`: niente avversari, si guida da soli |
| Larghezze stimate | dalle classi della viabilità regionale (3,2–8,5 m), 2,8 m stimati a vista su Via Bisano, poi **moltiplicate per 1,5** per renderle guidabili: la strada è più larga di quella vera |
| Una sola piazzola | `pitboxes: 1`; c'è `AC_HOTLAP_START_0` sulla griglia, Hotlap **da verificare** in gioco |
| Cronometraggio A–B | `AC_AB_START`/`AC_AB_FINISH` (convenzione dei mod di cronoscalata) e `data/map.ini` dalla build del 6 dicembre 2026; il comportamento completo della sessione è **da verificare** |
| Texture PNG | incorporate nel KN5 senza mipmap DDS: file grande; la conversione in DDS è prevista ([ADR 0005](../decisions/0005-textures-and-dds.md)) |
| Scenografia indicativa | edifici a volumi semplici, posizioni di muri, pali e arredo "aggiunto" indicative; profilo delle colline lontane approssimato oltre il DTM |
| Prestazioni | FPS in VR e collisioni dipendono dalla configurazione; nessuna misura sistematica |

Il controllo della qualità (test, viste dal KN5, prove in gioco) è descritto in
[10-verifica-e-qualita.md](10-verifica-e-qualita.md).

## 1.6 Gli attori

Il progetto è il risultato di più persone, programmi e fonti. La tabella dice chi ha fatto
che cosa; dove il ruolo è ricostruito dagli indizi nei file, è indicato come **dedotto**.

| Attore | Ruolo |
|---|---|
| **Il proprietario del progetto** | ha scelto la strada e la direzione del lavoro, ha deciso le priorità (fedeltà a Street View, oggetti fuori pista leggeri, aspetto curato), ha approvato download e installazioni, e ha **provato ogni versione in gioco in VR**, segnalando i difetti con screenshot F8 |
| **ChatGPT** (OpenAI) | conversazione d'origine: il nome della cartella esterna ("referenced-chatgpt-conversation") e l'analisi del 3 dicembre indicano che il progetto è partito da un archivio `actraks.zip` legato a una conversazione ChatGPT (**dedotto**); l'archivio conteneva già writer KN5, documenti e ADR datati 1 dicembre 2026, sviluppati e provati su Linux ([docs/handoff-windows.md](../handoff-windows.md)) |
| **OpenAI Codex** | spazio di lavoro iniziale su Windows: analisi dell'archivio, replica dell'ambiente (il rapporto del 3 dicembre cita "il runtime locale di Codex"), prima strada reale con DTM e scenografia del 3–4 dicembre (**dedotto** dalle date dei file e dal fatto che il progetto sta in una cartella di lavoro di Codex) |
| **Claude Code** (Anthropic) | sessioni successive, dal pomeriggio del 4 dicembre: tratto campione, vegetazione impostor, superfici, correzione del bug delle UV, recinzioni, arredo, segnaletica, rilascio e manuale |
| **Contributori di OpenStreetMap** | percorso della strada, edifici, muri, vigneti (ODbL 1.0) |
| **Regione del Veneto** | DTM LiDAR 5 m (IODL 2.0), DTM 25 m, grafo della viabilità regionale usato per le larghezze |
| **Poly Haven** | modelli di alberi e foto di asfalto, ghiaia, prato e pietra di partenza (CC0) |
| **Google Street View** | solo riferimento visivo per decidere dove mettere gli oggetti: nessuna immagine è inclusa |
| **Strumenti** | Blender 4.5 LTS (geometria e render di controllo), Python 3 (writer, pipeline, test con pytest, Ruff, mypy), Assetto Corsa, Content Manager, Custom Shaders Patch con Sol |

Fonti e licenze nel dettaglio: [04-dati-e-fonti.md](04-dati-e-fonti.md). Come si è arrivati
fin qui, giorno per giorno: [02-storia-e-metodo.md](02-storia-e-metodo.md).

## 1.7 Come leggere il manuale

| Se vuoi… | Leggi |
|---|---|
| solo guidare | [release/LEGGIMI.md](../../release/LEGGIMI.md) e la sezione 1.5 qui sopra |
| capire come è nato il tracciato e come è stato rilevato | [02-storia-e-metodo.md](02-storia-e-metodo.md) |
| capire come è fatto il codice | [03-architettura.md](03-architettura.md) |
| sapere da dove vengono i dati e come citarli | [04-dati-e-fonti.md](04-dati-e-fonti.md) |
| ricostruire questo tracciato da zero | [05-costruire-il-tracciato.md](05-costruire-il-tracciato.md) |
| fare un'altra strada con lo stesso metodo | [06-replicare-un-altro-tracciato.md](06-replicare-un-altro-tracciato.md) |
| sapere come sono fatti terreno, alberi, recinzioni e cartelli | [07-scenografia.md](07-scenografia.md) |
| aprire o modificare il `.blend` | [08-progetto-blender.md](08-progetto-blender.md) |
| capire il file KN5 e la cartella del tracciato | [09-formato-kn5-e-pacchetto-ac.md](09-formato-kn5-e-pacchetto-ac.md) |
| sapere come si controlla che tutto funzioni | [10-verifica-e-qualita.md](10-verifica-e-qualita.md) |
| modificare guardrail, recinzioni, arredo o strisce | [11-file-di-rilievo.md](11-file-di-rilievo.md) |
