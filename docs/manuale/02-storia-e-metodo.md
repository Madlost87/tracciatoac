# 2. Storia e metodo

Questo capitolo ricostruisce **come** è nato il tracciato: le tappe, giorno per giorno, e
il metodo di lavoro che si è consolidato strada facendo (rilievo su Street View, prove in
VR, regole di sicurezza, test). Chiude con le lezioni imparate dai bug più importanti.

## 2.1 Le fonti di questa cronologia

La cronologia è ricostruita da file, non dalla memoria. Dove un fatto è ricavato
indirettamente è segnato **dedotto**; dove non è stato possibile controllarlo, **da
verificare**.

| Fonte | Cosa dice | Pubblicata |
|---|---|---|
| [CHANGELOG.md](../../CHANGELOG.md) | elenco delle modifiche, con le cause dei bug corretti | sì |
| [docs/test-reports/](../test-reports/) | un rapporto per ogni fase, con data, esiti, installazioni e backup | sì |
| [docs/references/](../references/) | note del rilievo Street View | sì |
| [docs/decisions/](../decisions/) | ADR 0001–0015 | sì |
| [vision.md](../vision.md), [requirements.md](../requirements.md), [roadmap.md](../roadmap.md), [risks.md](../risks.md), [architecture.md](../architecture.md) | documenti di partenza, datati 1 dicembre 2026 | sì |
| [handoff-windows.md](../handoff-windows.md) | il "prompt di passaggio" da Linux a Windows | sì |
| `analisi-actraks.txt` (cartella esterna al repository) | analisi dell'archivio iniziale, 3 dicembre 2026 | no |
| `build/mizzole-castagne/LEGGIMI.txt`, `ricognizione-visiva.txt`, `*.log` | note e log delle build locali | no (`build/` è escluso da Git) |
| `ac_backups/` | una cartella per ogni installazione sostituita, con data e ora nel nome | no |
| trascrizioni locali delle sessioni Claude Code | ordine delle richieste del proprietario dal 4 dicembre pomeriggio | no |

Gli orari sono in ora italiana. Gli orari delle trascrizioni (registrati in UTC) sono stati
convertiti aggiungendo un'ora e coincidono con quelli dei backup e dei log.

## 2.2 Prima del 3 dicembre: l'archivio d'origine

Il punto di partenza è un archivio `actraks.zip`. Il nome della cartella esterna
("referenced-chatgpt-conversation…") indica che era legato a una conversazione con
ChatGPT (**dedotto**; la conversazione non è nel repository). L'archivio conteneva già:

- il **writer KN5 v5** in Python puro, un lettore diagnostico, il validatore, il
  generatore della cartella del tracciato e un'**installazione sicura**;
- l'add-on Blender con tre comandi (*Validate*, *Export*, *Install/Test*) e un circuito
  demo originale (`actx_demo_ring`) con il suo file "golden";
- la **pipeline OpenStreetMap**: percorso → linea centrale in metri → strada **piatta**;
- documenti e ADR 0001–0012, tutti datati **1 dicembre 2026**, e un esito di test su
  Linux con Blender 5.2.2 ([testing-strategy.md](../testing-strategy.md)).

Il principio guida era già scritto nella [visione](../vision.md): essere onesti sui limiti
e verificare in gioco prima di estendere. La [roadmap](../roadmap.md) di allora segnava il
DTM come "non iniziato" e il rischio T13 in [risks.md](../risks.md) diceva che nessuna
verifica in gioco era possibile senza Windows.

### Le decisioni architetturali (ADR)

| ADR | Data | In una riga |
|---|---|---|
| [0001](../decisions/0001-native-kn5-writer.md) | 1 dic | scrivere il KN5 direttamente invece di automatizzare ksEditor |
| [0002](../decisions/0002-kn5-v5-first-target.md) | 1 dic | puntare prima alla versione 5 del formato KN5 |
| [0003](../decisions/0003-pure-writer-separation.md) | 1 dic | separare il codice che usa Blender (`bpy`) dal writer puro, testabile senza Blender |
| [0004](../decisions/0004-project-license.md) | 1 dic | licenza GPL-3.0-or-later |
| [0005](../decisions/0005-textures-and-dds.md) | 1 dic | texture PNG nella prima versione, DDS con mipmap dopo |
| [0006](../decisions/0006-triangulation.md) | 1 dic | triangolare su una copia valutata della mesh, senza toccare la scena |
| [0007](../decisions/0007-coordinate-conversion.md) | 1 dic | conversione degli assi Blender → AC e gerarchia piatta (verifica in gioco allora pendente) |
| [0008](../decisions/0008-golden-file-testing.md) | 1 dic | test di regressione con file KN5 "golden" generati dal progetto |
| [0009](../decisions/0009-blender-versions.md) | 1 dic | supporto Blender 4.2 LTS e successivi |
| [0010](../decisions/0010-configuration.md) | 1 dic | configurazione sia in JSON sia nelle proprietà della scena Blender |
| [0011](../decisions/0011-openstreetmap-source.md) | 1 dic | OpenStreetMap come fonte della planimetria delle strade reali |
| [0012](../decisions/0012-local-projection.md) | 1 dic | proiezione Transverse Mercator locale per passare da gradi a metri |
| [0013](../decisions/0013-offline-terrain-prototype.md) | 3 dic | quote dal DTM LiDAR 5 m del Veneto (sfondo DTM 25 m), letti offline |
| [0014](../decisions/0014-real-road-joins-and-event.md) | 4 dic | terreno cucito ai bordi delle banchine, contesto OSM, START/FINISH da cronoscalata |
| [0015](../decisions/0015-grip-and-collisions.md) | 4 dic | grip di banchina ed erba presi da piste esistenti, collisioni con una mesh invisibile |

## 2.3 Cronologia, 3–5 dicembre 2026

### Mercoledì 3 dicembre: da Linux a Windows, prima strada vera

| Ora | Cosa | Fonte |
|---|---|---|
| giornata | Analisi in sola lettura di `actraks.zip`: "proof of concept concreto", ma compatibilità con AC non dimostrata; elenco di rischi (pacchetto non transazionale, backup con nomi a risoluzione di un secondo, controlli deboli sul JSON) | `analisi-actraks.txt` |
| ~15:00–15:30 | **Replica dell'ambiente su Windows** (spazio di lavoro OpenAI Codex, **dedotto**): Python in `.venv`, Blender 4.5.9 LTS portatile con hash verificato, 172 test passati, Ruff e mypy puliti; il KN5 demo ha lo **stesso SHA-256** del golden Linux. Demo installata in AC dopo conferma del proprietario | [2026-12-03-windows.txt](../test-reports/2026-12-03-windows.txt) |
| 15:40 | Due ipotesi di percorso dal grafo OSM: A (~7,4 km) e B (~15,2 km, via Trezzolano). Viene scelta la più corta (**dedotto** dalla lunghezza finale) | `ipotesi-a.geojson`, `ipotesi-b.geojson` |
| 16:04 | **Prima build di Mizzole–Castagnè** con quote dal DTM ([ADR 0013](../decisions/0013-offline-terrain-prototype.md)): KN5 di ~19 MB, poi installato | backup `…-20261203-163219` |
| 16:21–17:42 | Seconda build (~25,6 MB), installata alle 16:32; 179 test passati; log di build e di render | `tests.txt`, `build-log.txt`, `render-log.txt` |

### Giovedì 4 dicembre, mattina: raccordi, partenza, dettagli (fase Codex, dedotto)

Le build del mattino hanno un log ciascuna in `build/mizzole-castagne/`; i nomi dicono il
tema del passaggio.

| Ora | Log o file | Tema |
|---|---|---|
| 10:59 | `build-event.log`, `event-audit.log` | START, FINISH, semaforo statico e 98 m di rallentamento; terreno cucito alle banchine ([ADR 0014](../decisions/0014-real-road-joins-and-event.md)). Installato alle 11:08 |
| 12:03 | [track-reference-review.md](../track-reference-review.md) | esame in sola lettura di piste installate come riferimento di densità e stile; nessun asset copiato |
| 12:18–12:20 | `build-vine.log`, `build-bar.log` | vigneti e zona del bar alla partenza |
| 13:43 | `build-wide.log` (cartella `strada-larga/`) | larghezze stimate **moltiplicate per 1,5** |
| 13:46–14:06 | `build-detail.log`, `build-borders.log`, `build-building-types.log` | dettagli, bordi strada, tipi di edificio |
| 14:19–14:28 | `build-surveyed.log`, `build-landmarks.log`, `ricognizione-visiva.txt` | primo rilievo Street View **a campioni** (circa ogni km) e punti di riferimento (piazza Marconi a Castagnè) |
| 14:25–14:32 | `build-surfaces.log`, `build-final-scenery.log`, `build-plaza.log` | superfici, scenografia, piazza d'arrivo |
| 14:44–14:47 | `build-green.log`, `build-green-houses.log` | verde e case; installata alle 14:48 |

Lo stato di fine mattina è riassunto in `build/mizzole-castagne/LEGGIMI.txt` e nel
[rapporto dei controlli statici](../test-reports/2026-12-04-real-road-static-checks.md):
7,39 km, quota 88,2 → 439,5 m, 333.036 triangoli, nessuna strada sospesa sui 7.402 punti
controllati. Il proprietario ha fatto un giro su quella versione.

### Giovedì 4 dicembre, pomeriggio e sera: inizio delle sessioni Claude Code

| Ora | Richiesta del proprietario (riassunta) | Risultato | Fonte |
|---|---|---|---|
| 15:19–15:25 | Ritrovare la cartella del progetto, riassumere il lavoro fatto e andare avanti. Sceglie di rifinire un **tratto campione** di 300–500 m. Fissa tre regole che resteranno valide: usare Street View come riferimento ed essere fedeli; tenere leggerissimi gli oggetti fuori pista; ottimo effetto visivo ma leggero | tratto 40–520 m con muri, ponticello, recinzione, bosco, frutteto, vigneto, pali con cavi; −3.812 triangoli. Installato alle 15:55 | [2026-12-04-sample-section.md](../test-reports/2026-12-04-sample-section.md) |
| 16:01–16:04 | Sostituire le chiome "sagomate" con vegetazione in PNG trasparenti incrociate a X, presa da un database online; approva il download dei modelli Poly Haven. Chiede anche asfalto più fedele, erba meno finta e un controllo dei "buchi" all'orizzonte | **vegetazione impostor su tutti i 7,4 km**, orizzonte chiuso, grip ed erba corretti, collisioni invisibili ([ADR 0015](../decisions/0015-grip-and-collisions.md)); 344.594 triangoli. Installata alle 16:41 | [2026-12-04-full-route-impostors.md](../test-reports/2026-12-04-full-route-impostors.md) |
| 16:43 | Aggiungere muro e guardrail visti su Street View e curare molto asfalto, erba e paesaggio | **asfalto senza piastrelle** (UV lungo la strada), prato su 16 m, ~1.060 **ulivi** veri, **muri a secco**, guardrail di Via della Torre. Installata alle 17:24 | [2026-12-04-surfaces-olives-walls.md](../test-reports/2026-12-04-surfaces-olives-walls.md) |
| 17:37–17:42 | Prova in VR sotto temporale; segnala molti **"buchi azzurri"** nell'ambiente | controlli geometrici: chiuse le testate del terreno (installata alle 18:10) | idem |
| 19:23 | Approva di togliere le pozzanghere RainFX | asfalto bagnato uniforme; installata alle 19:27 | idem |
| 19:45 | Precisa che i buchi erano anche nell'ambiente, non solo sulla strada | superfici naturali dichiarate ruvide per CSP; installata alle 19:53. Causa **non confermata** | idem |

### Venerdì 5 dicembre: la causa vera, poi alberi, recinzioni e segnaletica

| Ora | Richiesta (riassunta) | Risultato | Fonte |
|---|---|---|---|
| 08:42–08:43 | Manda uno screenshot F8 della partenza con meteo **sereno** | la vista ricostruita dal KN5 riproduce il difetto: **le UV erano le tangenti** (sezione 2.7). Correzione, nuovo test, installata alle 08:55 | [2026-12-04-surfaces-olives-walls.md](../test-reports/2026-12-04-surfaces-olives-walls.md) |
| 08:57 | Aggiungere alberi | **boschetti**: 88 gruppi tra i campi, boschi di sfondo più fitti (da 6.079 a 13.260 alberi). Installata alle 09:04 | idem |
| 09:08–09:12 | Lavorare sui contorni: quattro tipi di recinzione e ringhiere, piazzate dove si vedono su Street View, a filo strada se vicine e oltre 2 m se lontane; evitare grandi distese verdi vuote | nuovo giro Street View **ogni 50 m**: 35 recinzioni, 74 elementi d'arredo, 15 guardrail, segnaletica orizzontale, 28 **siepi**. 472.140 triangoli, KN5 ~98 MB. Installata alle 10:33 | idem, [street-view-full-route.md](../references/street-view-full-route.md) |
| 10:35 | Documentare tutto il progetto (storia, attori, fonti, architettura, Blender, come replicarlo) e pubblicarlo su GitHub con il tracciato scaricabile | questo manuale, `release/`, `scripts/make_release.py`, `scripts/render_kn5_views.py` | [README.md](../../README.md) |

![Rete parapalloni e recinzioni a paletti intorno a 5240 m, Via della Torre](img/recinzioni-5240m.jpg)

### Le tappe in sintesi

| Tappa | Quando | Dove è documentata |
|---|---|---|
| Exporter e writer KN5 | entro 1 dic | ADR 0001–0010, [CHANGELOG.md](../../CHANGELOG.md) |
| Pipeline OSM (strada piatta) | entro 1 dic | ADR 0011–0012, [osm-import.md](../osm-import.md) |
| Terreno dal DTM | 3 dic | [ADR 0013](../decisions/0013-offline-terrain-prototype.md) |
| Strada reale installata in AC | 3 dic, pomeriggio | backup in `ac_backups/` |
| Raccordi e allestimento di gara | 4 dic, 10:59 | [ADR 0014](../decisions/0014-real-road-joins-and-event.md) |
| Tratto campione | 4 dic, 15:55 | [rapporto](../test-reports/2026-12-04-sample-section.md) |
| Impostor su tutto il percorso | 4 dic, 16:41 | [rapporto](../test-reports/2026-12-04-full-route-impostors.md) |
| Superfici, ulivi, muri | 4 dic, 17:24 | [rapporto](../test-reports/2026-12-04-surfaces-olives-walls.md) |
| Bug dei "buchi azzurri" (UV = tangenti) | segnalato 4 dic, corretto 5 dic 08:55 | idem, sezione "Causa trovata" |
| Boschetti | 5 dic, 09:04 | idem, "Gruppi di alberi" |
| Recinzioni, arredo, segnaletica, siepi | 5 dic, 10:33 | idem, "Recinzioni, arredo stradale e segnaletica" |

In tutto, tra il 3 dicembre pomeriggio e il 5 dicembre alle 10:33, la cartella
`ac_backups/` contiene **20 installazioni sostituite**: con quella attuale fanno 21
installazioni (alcune reinstallano lo stesso KN5 con file accessori aggiornati).

## 2.4 Il metodo: rilievo visivo su Street View

Il rilievo è il cuore della fedeltà del tracciato. Nessuna immagine viene copiata: si
guarda, si annota, si traduce in righe di dati.

### Dalla stazione al punto di vista

1. La linea centrale (`mizzole_castagne.centerline.json`) ha un punto ogni 2 m. La
   **stazione** è la distanza in pianta dalla partenza, quindi la stazione *S* cade sul
   punto numero *S*/2.
2. Le coordinate locali del punto (metri, X est / Y nord) si riportano in latitudine e
   longitudine con la proiezione inversa del progetto
   (`LocalProjection.to_latlon` in `src/ac_track_exporter/geo/projection.py`).
3. La direzione di marcia in quel punto dà la **rotta** (heading) in gradi.
4. Con questi tre numeri si apre Street View direttamente nel punto, guardando avanti:
   `https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=<lat>,<lon>&heading=<gradi>&pitch=0&fov=90`
   (formato **dedotto** dalle trascrizioni delle sessioni; lo script che genera i link era
   temporaneo e non è nel repository).

Sinistra e destra sono sempre riferite al senso di marcia verso Castagnè. Per ogni vista
si annota anche la **data delle immagini**: quasi tutto il percorso ha foto di aprile 2026,
alcuni tratti febbraio 2023, aprile o agosto 2023, luglio o agosto 2024.

### I giri di rilievo

| Giro | Passo | Cosa ha prodotto |
|---|---|---|
| 4 dic, mattina | campioni circa ogni km, più punti aggiuntivi | `ricognizione-visiva.txt`: carattere dei tratti, primo guardrail a 1,5 km, piazza di Castagnè. Ai campioni 0,5 e 5 km la vista non era utilizzabile; il 7 km non osservato |
| 4 dic, pomeriggio | 0–500 m fitto | [sample-section-0-500.md](../references/sample-section-0-500.md): scuola, muri, ponticello, bosco, vigneto, pali |
| 4 dic, pomeriggio | ogni 400 m, 900–7300 m | [street-view-full-route.md](../references/street-view-full-route.md): asfalto per zona, uliveti, fasce boscate, muri a secco |
| 5 dic, mattina | **ogni 50 m**, tutto il percorso | i quattro file `assets/mizzole-*-streetview.json`: guardrail, recinzioni, arredo, segnaletica |

### Che cosa si osserva e come si scrive

Per ogni stazione si guarda: tipo e colore dell'asfalto; strisce (mezzeria tratteggiata,
continua, doppia o assente; bordi; attraversamenti); che cosa c'è ai lati e a che distanza
dal bordo (bosco, ulivi, vigneti, case, muri, reti); oggetti puntuali (cartelli, lampioni,
delineatori, cassonetti, armadi tecnici).

Ogni osservazione diventa una riga JSON con stazione di inizio e fine, lato, tipo,
distanza dal bordo, altezza e un campo `reference` che dice **che cosa si è visto, dove e
in che data** (per esempio una rete verde a 3–5 m vista a 950 m nelle foto di aprile 2026).
Per l'arredo il campo `source` distingue ciò che è **visto** (`street_view`) da ciò che è
**aggiunto** dove c'era posto (`placed`), così nessuno scambia un'aggiunta per un rilievo.
Il formato completo è in [11-file-di-rilievo.md](11-file-di-rilievo.md).

Regole di posa adottate: mai oggetti sulla carreggiata; cartelli rivolti verso chi arriva;
cassonetti, panchine e bidoni a 1,6–3 m dal bordo; spostamento automatico se un oggetto
tocca muri, case o recinzioni; una riga oltre la fine del percorso **ferma la build**.

![Il cartello CASTAGNÈ a 6940 m, rilevato su Street View](img/cartello-castagne.jpg)

### Limiti del rilievo

È un rilievo **visivo**, non topografico: le distanze sono stimate a occhio, le posizioni
di muri, pali e arredo sono indicative, e alcune foto hanno anni diversi. Le larghezze
della strada non sono state misurate (sezione 1.5 della [Panoramica](01-panoramica.md)).

## 2.5 Il metodo: il ciclo di prova in gioco

Ogni versione segue lo stesso giro:

1. **Build** in una cartella separata (`build/mizzole-castagne/campione/`), senza toccare
   la versione installata.
2. **Controlli offline**: test, validazione, audit e render (sezione 2.6).
3. **Installazione** con backup (sezione 2.6), poi verifica SHA-256 degli 8 file installati.
4. **Prova del proprietario in VR**, con CSP 0.2.7 e il meteo Sol.
5. **Segnalazione**: descrizione a parole e, quando serve, uno **screenshot F8** (finisce
   nella cartella `screens` di Assetto Corsa). Insieme allo screenshot si leggono il meteo
   della sessione in `cfg/race.ini` e i log di CSP e di AC.
6. **Confronto**: la stessa inquadratura viene rifatta due volte, dalla scena Blender e
   dalla **geometria riletta dal KN5** con `scripts/render_kn5_views.py` (posizione
   dell'occhio, angolo di campo e direzione come in gioco). Se la vista dal KN5 riproduce
   lo screenshot e quella da Blender no, il difetto nasce nell'esportazione; se lo
   riproducono entrambe, nasce nella scena; se nessuna delle due, va cercato in gioco
   (CSP, meteo, impostazioni).

Questo confronto è entrato nel metodo il 5 dicembre, dopo il bug delle UV: per un giorno
i controlli avevano guardato solo la scena Blender e il KN5 **senza texture**, e non
potevano vedere il problema.

![Ringhiere su muretto nel borgo di Pian di Castagnè, intorno a 4860 m](img/ringhiera-4860m.jpg)

## 2.6 Il metodo: sicurezza e disciplina dei test

### Regole di sicurezza

| Regola | Come è applicata |
|---|---|
| Prima il piano, poi l'azione | l'installazione ha `dry_run=True` di default: mostra cosa farebbe; serve `--apply` per eseguire (`track/install.py`, comando `install` della CLI) |
| Backup sempre, fuori dal gioco | `--backup-dir` è obbligatorio e deve stare **fuori** da `content/tracks`; la versione sostituita viene spostata in `ac_backups/<slug>-<data-ora>` |
| Mai sovrascrivere contenuti altrui | si sostituisce solo una cartella con il manifest `ac_track_exporter.json` del progetto, e solo con `--overwrite` |
| Mai con il gioco aperto | prima di installare si controlla che `acs.exe` non sia in esecuzione (`Get-Process acs`) |
| Verifica dopo la copia | SHA-256 di ogni file installato confrontato con quello della build |
| Consenso del proprietario | download di modelli e installazioni solo dopo un suo sì esplicito |
| Niente contenuti di terzi | nessun file Kunos o di altre piste copiato; `.gitignore` esclude KN5, DDS, dati geografici personali e configurazioni locali |
| Build separate | ogni variante in una sua cartella (`strada-larga/`, `campione/`); Blender conserva il `.blend1` precedente |

### Disciplina dei test

| Data | Test Python | Note |
|---|---|---|
| 1 dic (Linux) | 172 | dichiarato in [handoff-windows.md](../handoff-windows.md) |
| 3 dic | 172 (171 + 1 Blender) | stesso hash del golden su Windows |
| 3–4 dic | 179 | con DTM e larghezze variabili |
| 4 dic, tratto campione | 194 + 1 saltato | |
| 4–5 dic | 201 + 1 saltato | test Blender per le UV aggiunto il 5 dicembre |
| 5 dic | **210 + 1 saltato** | 9 nuovi test sulla segnaletica |

Il test "saltato" è quello che lancia Blender da pytest: viene saltato quando Blender non è
raggiungibile da quell'ambiente, e infatti la suite Blender si lancia a parte
(`tests/blender/run_blender_tests.py`). A ogni build si controllano anche Ruff e mypy.

Oltre ai test ci sono **audit** a ogni build: raccordo terreno–banchine (7.402 punti,
scarto massimo 0,3 mm), allineamento di partenza e traguardo, edifici sopra la strada,
bordi aperti del terreno, e la scansione `scripts/scan_sky_holes.py`, che lancia raggi
dall'occhio del pilota lungo tutto il percorso, con il culling delle facce posteriori come
in AC. Il [CHANGELOG](../../CHANGELOG.md) deve annotare ogni modifica che cambia i byte di
un KN5 golden. Dettagli in [10-verifica-e-qualita.md](10-verifica-e-qualita.md).

Una regola pratica emersa: **ogni bug trovato lascia un test**. Il bug delle UV ha
lasciato un test Blender; la panchina oltre la fine del percorso ha lasciato un controllo
che ferma la build.

## 2.7 Lezioni imparate: i bug importanti

### Il bug dei "buchi azzurri": le tangenti al posto delle UV

È il bug più istruttivo del progetto.

- **Sintomo** (4 dicembre, in VR): "buchi azzurri" nel paesaggio, sagome strane, asfalto a
  piastrelle. La sessione era sotto temporale, quindi le prime ipotesi sono state la
  pioggia (pozzanghere RainFX), la foschia e la geometria dell'orizzonte. Ognuna è stata
  corretta, nessuna risolveva.
- **Svolta** (5 dicembre): uno screenshot F8 con meteo **sereno** mostra edifici senza
  finestre e con strisce diagonali, muri a righe, alberi come lastre verdi a strisce con
  il cielo in mezzo. Non c'entravano né pioggia né foschia.
- **Prova**: la stessa inquadratura ricostruita dal KN5 riproduce lo screenshot; quella
  da Blender no. Confronto triangolo per triangolo: **0 UV uguali su 358.096**. Al posto
  delle UV il KN5 conteneva le prime due componenti della **tangente**.
- **Causa**: in `addon/blender_adapter.py` il riferimento alla mappa UV veniva preso prima
  di `calc_tangents()`, che rialloca i dati della mesh; le UV lette dopo venivano da
  memoria già liberata, riempita con le tangenti. Il difetto c'era **dalla prima
  esportazione**.
- **Correzione**: le UV si copiano prima del calcolo delle tangenti. Nuovo test Blender: le
  UV raccolte devono coincidere con quelle calcolate dal percorso in Python puro (falliva
  prima della correzione).
- **Lezione**: un controllo vale quanto il dato che guarda. Bisogna controllare **ciò che
  riceve il gioco**, con le texture, non la scena di partenza.

### Gli altri bug

| Problema | Causa | Correzione | Fonte |
|---|---|---|---|
| Mappa, contorno e anteprima a testa in giù | immagini specchiate in verticale (sud in alto); invisibile sull'anello demo, simmetrico | nord in alto | [CHANGELOG.md](../../CHANGELOG.md) |
| Strada sospesa sul terreno | il terreno veniva solo abbassato sotto la strada | triangolazione vincolata sugli stessi vertici delle banchine | [ADR 0014](../decisions/0014-real-road-joins-and-event.md) |
| Texture schiacciate sulle facciate | proiezione X/Z per tutte le pareti | proiezione nel piano di ogni parete | ADR 0014 |
| Auto ingestibile fuori strada | erba con damping 0,1, come la sabbia | banchina 0,88 ed erba 0,74, senza damping, confrontati con piste esistenti | [ADR 0015](../decisions/0015-grip-and-collisions.md) |
| Guardrail e muri attraversabili | nessuna collisione | mesh invisibile `1WALL_proxy` | ADR 0015 |
| Sagome scure accanto alla strada | le pareti di collisione erano visibili: il flag "non renderizzabile" da solo non bastava | materiale del tutto trasparente con alpha test | [rapporto](../test-reports/2026-12-04-surfaces-olives-walls.md) |
| Cielo sotto le colline | bordo esterno dell'orizzonte più basso dell'occhio dalla parte alta del percorso | anello di chiusura sempre sopra il punto più alto della strada, a ~11 km (entro i 15 km del far plane VR) | idem |
| Fessure alle due estremità | testate del terreno chiuse con un lato, asfalto e banchine con tre | stessi punti per tutti | idem |
| Asfalto ed erba "a piastrelle" | UV planari ogni 3 m su texture 1k; prato ripetuto ogni 4 m | UV lungo la strada con ripetizione ogni 16 m; prato su 16 m con scala e rotazione variabili (aggravato dal bug delle UV) | idem |
| "Ulivi" che non erano ulivi | latifoglie tinte di grigio | impostor da modelli d'ulivo CC0, in filari | idem |
| Erba in banchina come una siepe | due fasce continue per lato | una fascia più bassa e interrotta | [CHANGELOG.md](../../CHANGELOG.md) |
| Riflessi del cielo sotto la pioggia | pozzanghere RainFX e superfici naturali non dichiarate ruvide | niente pozzanghere; superfici naturali in `ROUGH_MATERIALS` | idem |
| Mezzeria sopra le strisce pedonali | linee non interrotte | stop 1 m prima e dopo | [rapporto](../test-reports/2026-12-04-surfaces-olives-walls.md) |
| Pali davanti ai cartelli | pali e pannelli sullo stesso piano | pannelli 5 cm davanti ai pali | idem |
| Panchina sparita | oltre la fine del percorso, scartata senza avviso | spostata; ora una riga fuori percorso ferma la build | idem |

### In sintesi

1. **Guardare ciò che riceve il gioco**: le viste ricostruite dal KN5 sono il controllo
   più affidabile prima della prova in VR.
2. **Le prove in gioco non si sostituiscono**: tutti i controlli offline erano verdi
   mentre il KN5 aveva le UV sbagliate.
3. **Uno screenshot vale più di una descrizione**, soprattutto se fatto in condizioni
   neutre (meteo sereno): toglie di mezzo le ipotesi sbagliate.
4. **Nessun errore silenzioso**: un dato scartato deve fermare la build o almeno avvisare.
5. **Rilievo prima della regola**: le strisce erano generate da una regola sul raggio di
   curva; il rilievo ogni 50 m le ha sostituite con quelle vere.
6. **Leggerezza**: sagome a X, texture piccole, collisioni separate. Il tracciato completo
   resta sotto i 500.000 triangoli.

Per rifare tutto da capo si parte da
[05-costruire-il-tracciato.md](05-costruire-il-tracciato.md); per applicare lo stesso
metodo a un'altra strada, da [06-replicare-un-altro-tracciato.md](06-replicare-un-altro-tracciato.md).
