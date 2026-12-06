# 05 — Costruire il tracciato da zero

Questo capitolo porta da un PC Windows "pulito" al tracciato **Mizzole – Castagnè via Bisano**
installato in Assetto Corsa, ricostruito con le proprie mani a partire dai dati aperti.

Se vuoi solo **guidare**, non ti serve nulla di tutto questo: scarica
`release/actx_mizzole_castagne.zip` e segui [release/LEGGIMI.md](../../release/LEGGIMI.md).
Questo capitolo è per chi vuole rigenerare il pacchetto, controllare che la build sia
riproducibile o prepararsi a fare un altro tracciato
([06-replicare-un-altro-tracciato.md](06-replicare-un-altro-tracciato.md)).

Convenzioni usate qui sotto:

- `<cartella-progetto>` è la cartella che scegli tu per contenere il repository e gli strumenti
  (per esempio `D:\ac-progetti`);
- `<cartella AC>\content\tracks` è la cartella dei tracciati del gioco (su Steam di solito
  `...\steamapps\common\assettocorsa\content\tracks`);
- tutti i comandi sono per **Windows PowerShell 5.1** (quella preinstallata). In PowerShell 5.1
  `&&` non esiste: i comandi vanno lanciati uno alla volta, nell'ordine dei blocchi.

## 1. Che cosa serve

| Componente | Versione | Perché serve | Dove si prende |
|---|---|---|---|
| Windows | 10 o 11, 64 bit | sistema su cui il progetto è stato costruito e provato (Windows 10 Pro 22H2) | — |
| Python | **3.10 o successivo** (`requires-python = ">=3.10"` in [pyproject.toml](../../pyproject.toml)); consigliato 3.11 o 3.12 (sul PC di sviluppo: 3.12) | strumenti a riga di comando: `inspect`, `install`, OSM, test, creazione degli zip | https://www.python.org/downloads/windows/ oppure `winget install Python.Python.3.12` |
| Blender | **4.5 LTS**, versione *portable* (zip); provata la 4.5.9 | la build gira **dentro** Blender, che fa da "contenitore" della geometria | https://www.blender.org/download/lts/4-5/ — archivio diretto: https://download.blender.org/release/Blender4.5/ |
| Git | qualsiasi recente | scaricare il repository e aggiornarlo (facoltativo: basta anche lo zip) | https://git-scm.com/download/win oppure `winget install Git.Git` |
| Assetto Corsa | PC (Steam) | per provare il risultato | — |
| Custom Shaders Patch | consigliata (provata la 0.2.7) | erba, pioggia e luci del file `extension/ext_config.ini` | tramite Content Manager |

Note pratiche:

- Il codice del progetto **non ha dipendenze esterne** a runtime (vedi `dependencies = []` in
  [pyproject.toml](../../pyproject.toml)): gira identico nel Python di Blender (3.11 per la 4.5)
  e nel tuo Python. Le dipendenze "dev" (`pytest`, `ruff`, `mypy`) servono solo per i test.
- Blender **non va installato**: si scompatta lo zip ed è pronto. Puoi verificarlo con il file
  `.sha256` pubblicato nella stessa cartella di download.blender.org.
- Una GPU dedicata non serve per la build. Aiuta per i render di controllo (paragrafo 6).
- Spazio su disco (stima): Blender scompattato circa 1 GB; una build completa circa 250 MB
  (`.blend` ~84 MB, KN5 ~98 MB, più copie di sicurezza `.blend1`); gli zip di release circa
  125 MB.

## 2. Cartelle consigliate

Gli script non impongono una disposizione, ma questa è quella usata durante lo sviluppo e
tiene Blender fuori dal repository:

```text
<cartella-progetto>\
├── tracciatoac\                      il repository (git clone)
│   ├── projects\mizzole-castagne.json   file di progetto d'esempio
│   ├── track-sources\mizzole-castagne\  dati di ingresso pubblicabili
│   ├── assets\                          texture, impostor, rilievi Street View (JSON)
│   ├── scripts\  src\  docs\  release\  tests\
│   └── build\                           (creata dalla build, esclusa da git)
└── tools\
    ├── blender-4.5.9-windows-x64\blender.exe
    └── blender-user\                    preferenze isolate di Blender (facoltativa)
```

## 3. Scaricare il repository

Con Git:

```powershell
cd <cartella-progetto>
```

```powershell
git clone https://github.com/Madlost87/tracciatoac.git
```

```powershell
cd tracciatoac
```

Senza Git: sulla pagina GitHub, **Code → Download ZIP**, poi scompatta in `<cartella-progetto>`
e rinomina la cartella in `tracciatoac` (lo zip si chiama di solito `tracciatoac-main`).

## 4. Ambiente Python

Crea un ambiente virtuale nella cartella del repository e installa il pacchetto in modalità
"modificabile" con gli strumenti di sviluppo. Tutti i comandi seguenti si lanciano dalla
radice del repository.

```powershell
py -3.12 -m venv .venv
```

(se hai un'altra versione ≥ 3.10, cambia `-3.12`; senza il launcher `py` usa
`python -m venv .venv`)

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade pip
```

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

Non serve "attivare" l'ambiente: negli esempi si chiama sempre
`.\.venv\Scripts\python.exe` direttamente.

In alternativa, [requirements-windows.txt](../../requirements-windows.txt) contiene le versioni
esatte installate sul PC di sviluppo il 3 dicembre 2026 (pytest 9.2.0, ruff 0.17.6, mypy 2.4.1
e il progetto stesso con `-e .`): `.\.venv\Scripts\python.exe -m pip install -r requirements-windows.txt`.
Funziona solo se quelle versioni sono disponibili per il tuo Python (da verificare su versioni
diverse dalla 3.12).

Verifica che tutto sia a posto (i test non usano la rete e non hanno bisogno di Blender):

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Il 4 dicembre 2026 il risultato era 201 test superati e 1 saltato (il test di integrazione
Blender, che si salta se non trova l'eseguibile; vedi la variabile `ACTX_BLENDER` qui sotto).

## 5. Variabili d'ambiente

Si impostano nella finestra PowerShell da cui lancerai la build; valgono finché la chiudi.

| Variabile | Valore | A cosa serve | Obbligatoria? |
|---|---|---|---|
| `PYTHONUTF8` | `1` | forza UTF-8 per l'output di Python. Alcune stampe contengono `©` o lettere accentate e la console Windows (cp1252) può sollevare `UnicodeEncodeError` o mostrare caratteri strani nei log | consigliata |
| `BLENDER_USER_RESOURCES` | `<cartella-progetto>\tools\blender-user` | tiene preferenze ed estensioni di questo Blender separate da quelle di un eventuale Blender già installato | facoltativa (con `--factory-startup` le preferenze vengono comunque ignorate) |
| `ACTX_BLENDER` | percorso di `blender.exe` | usata solo dal test di integrazione [tests/integration/test_blender_headless.py](../../tests/integration/test_blender_headless.py) | solo per i test |

```powershell
$env:PYTHONUTF8 = "1"
```

```powershell
$env:BLENDER_USER_RESOURCES = "<cartella-progetto>\tools\blender-user"
```

Comodo anche tenere il percorso di Blender in una variabile della sessione:

```powershell
$blender = "<cartella-progetto>\tools\blender-4.5.9-windows-x64\blender.exe"
```

```powershell
& $blender --version
```

Deve rispondere `Blender 4.5.x LTS`.

## 6. I dati di ingresso

La build legge i dati reali da una cartella "sorgente" indicata nel file di progetto. Nel
repository pubblicato è `track-sources/mizzole-castagne/`. Quali file ci sono esattamente
dipende dalle loro licenze: **vedi [track-sources/README.md](../../track-sources/README.md)**.

Questa tabella dice che cosa usa davvero lo script
[build_real_road.py](../../scripts/build_real_road.py) e che cosa succede se il file manca:

| File (nella cartella sorgente) | Contenuto | Se manca |
|---|---|---|
| `route.json` | sequenza dei nodi OSM del percorso: `node_ids`, `coordinates` (`[lon, lat]`), `way_ids` ([riga 75](../../scripts/build_real_road.py)) | **errore**: la build si ferma subito |
| `dtm\*.asc` | quote LiDAR 5 m della Regione del Veneto, griglie ESRI ASCII ([riga 86](../../scripts/build_real_road.py)) | **errore** `TerrainError: no terrain grids supplied` |
| `background-20m.asc` | DTM 25 m ricampionato a 20 m, per il terreno lontano ([righe 87-88](../../scripts/build_real_road.py)) | la build continua, ma il terreno si ferma a 120 m dalla strada (griglia da 10 m invece che da 20 m su ±1 km, [righe 199-200](../../scripts/build_real_road.py)) e l'orizzonte usa un profilo approssimato |
| `regional-roads.geojson` | grafo stradale regionale con l'attributo `c_largh` (classe di larghezza) ([riga 120](../../scripts/build_real_road.py)) | **errore**: il file viene letto senza controllo |
| `context-features.json` | edifici, muri e vigneti OSM attorno alla strada ([righe 251-256](../../scripts/build_real_road.py)) | la build continua senza case, muri e vigneti |
| `guardrails.json` + `moduli-bordo-strada.blend` | primo tratto di guardrail rilevato e la libreria Blender con il profilo "Guardrail singolo a doppia onda" ([roadside_adapter.py:18-48](../../src/ac_track_exporter/addon/roadside_adapter.py)) | senza `guardrails.json` **nessun** guardrail, nemmeno quelli di `assets/mizzole-guardrails-streetview.json`; con `guardrails.json` ma senza il `.blend` → errore |
| `materials/asphalt_02_diff_1k.png` | asfalto CC0 Poly Haven | usato solo se manca `assets/surfaces/road_provincial.png` (che nel repository c'è): di fatto non serve |

Altri file della cartella sorgente (`lidar-coverage.geojson`, `lidar-metadata.xml`,
`background-provenance.json`) documentano la provenienza ma la build non li legge.

Oltre alla cartella sorgente, la build usa file del repository trovati **rispetto alla
posizione degli script**, non al file di progetto: `assets/mizzole-*-streetview.json`,
`assets/surfaces/*.png`, `assets/vegetation/*.png`, `assets/props/*.png` e
`assets/mizzole-csp.ini` (per esempio [build_real_road.py:264](../../scripts/build_real_road.py),
[impostors.py:15](../../src/ac_track_exporter/addon/impostors.py)). Se mancano, le parti
corrispondenti vengono saltate in silenzio (niente impostor, niente recinzioni, ecc.): se il
risultato ti sembra "spoglio", controlla prima che `assets/` sia completa.

**Se un file manca** (per esempio perché la sua licenza non ne permette la ripubblicazione):
il capitolo [04-dati-e-fonti.md](04-dati-e-fonti.md) spiega, file per file, da dove viene,
con quale licenza e come riscaricarlo. Mettilo nella cartella sorgente con lo stesso nome.

## 7. Il file di progetto

La build riceve un solo argomento: un piccolo file JSON. Quello d'esempio è
`projects/mizzole-castagne.json`:

```json
{
  "source_dir": "../track-sources/mizzole-castagne",
  "output_dir": "../build/mizzole-castagne",
  "slug": "actx_mizzole_castagne",
  "name": "Mizzole - Castagne via Bisano"
}
```

| Chiave | Obbligatoria | Significato |
|---|---|---|
| `source_dir` | sì | cartella dei dati di ingresso |
| `output_dir` | sì | dove scrivere i risultati (creata se manca) |
| `slug` | sì | nome della cartella del tracciato e del KN5; solo minuscole, cifre e `_`, massimo 63 caratteri ([package.py:35](../../src/ac_track_exporter/track/package.py)). Con il valore `actx_mizzole_castagne` la build aggiunge anche le luci e il file CSP (vedi sotto) |
| `name` | sì | nome mostrato nel gioco (`ui_track.json`) |
| `bump_min_radius_m` | no | soglia (m, predefinita 100) sotto cui `repair_bumps` corregge le buche del profilo; vedi [06](06-replicare-un-altro-tracciato.md) §3 |
| `continuous_grade_m` | no | lista di tratti `[da, a]` in metri dalla partenza da trasformare in **una** salita o discesa continua (o in un pianoro); si compila con la procedura del paragrafo 15 |
| `forced_grade_m` | no | lista di `[da, a, pendenza_%, ricongiungimento]` (metri, metri, %, metri): da `da` ad `a` la strada sale o scende con quella pendenza anche se il DTM non lo mostra, poi torna alle quote misurate a `ricongiungimento`; paragrafo 15.5 |
| `tracks_dir` | no | percorso di `content\tracks`; viene solo scritto nelle impostazioni dell'add-on dentro il `.blend` ([riga 444](../../scripts/build_real_road.py)). Se manca resta vuoto: nessun problema |

Dettagli verificati nel codice:

- i percorsi relativi sono risolti **rispetto alla cartella del file di progetto**, non alla
  cartella da cui lanci il comando ([build_real_road.py:69-73](../../scripts/build_real_road.py)).
  Con il file d'esempio in `projects\`, `../track-sources/...` punta a
  `<repository>\track-sources\mizzole-castagne` e `../build/...` a `<repository>\build\mizzole-castagne`;
- il file è letto con `utf-8-sig`, quindi va bene anche se il Blocco note aggiunge il BOM;
- il caso speciale [build_real_road.py:412-428](../../scripts/build_real_road.py): **solo** se
  lo slug è esattamente `actx_mizzole_castagne`, la build scrive `extension/ext_config.ini`
  partendo da [assets/mizzole-csp.ini](../../assets/mizzole-csp.ini) e aggiungendo le luci
  notturne, i fuochi e i fumogeni di [mizzole_lighting.py](../../src/ac_track_exporter/track/mizzole_lighting.py)
  (una luce per lampione, vedi [07](07-scenografia.md) §7.12), poi aggiorna l'impronta nel
  manifest. Con un altro slug il pacchetto esce **senza**
  configurazione CSP: niente GrassFX, regolazioni RainFX né luci.

Per prove personali (altre cartelle di output, percorsi assoluti) crea una copia con nome
`*.local.json`, per esempio `projects\mio.local.json`: la regola `*.local.json` di
[.gitignore](../../.gitignore) la tiene fuori da git.

## 8. Lanciare la build

Dalla radice del repository, con le variabili del paragrafo 5 impostate:

```powershell
& $blender --background --factory-startup --python-exit-code 2 --python scripts\build_real_road.py -- --project projects\mizzole-castagne.json
```

Che cosa significano le opzioni:

- `--background`: nessuna finestra; Blender esegue lo script e si chiude;
- `--factory-startup`: ignora preferenze e add-on dell'utente, così la build è uguale su ogni PC;
- `--python-exit-code 2`: se lo script va in errore Blender esce con codice 2 (altrimenti
  uscirebbe con 0 anche dopo un errore). Controllalo con `$LASTEXITCODE`;
- tutto ciò che segue `--` è per lo script, non per Blender.

Per tenere un registro (utile per confrontare build diverse):

```powershell
& $blender --background --factory-startup --python-exit-code 2 --python scripts\build_real_road.py -- --project projects\mizzole-castagne.json *> build\build.log
```

(la cartella `build` deve esistere: la prima volta creala con `New-Item -ItemType Directory -Force build`.
In PowerShell 5.1 il file viene scritto in UTF-16: il Blocco note lo apre senza problemi.)

### Che cosa stampa

L'ordine dei messaggi segue le fasi dello script. Esempio abbreviato: i numeri vengono dai
registri del 4 dicembre 2026; le righe `Road markings`, `Fences` e `Furniture` sono state
aggiunte il 5 dicembre e qui sono mostrate senza valori:

```text
Centerline: 3701 samples
Elevation: 88.2 -> 439.5 m
Estimated widths: 4.2 -> 9.8 m
Terrain: 57605 vertices, 56697 quads, 0 outer samples clipped
Road markings: {...}, ... quads
Light scenery: {'trees': 578, 'bushes': 770, ...}
Sample section: {...}
Fences: {...}
Furniture: {...}
Vegetation: {...}
Horizon: {'rings': 5, 'triangles': 2027, ...}
Collisions: {'wall_stations': 322, 'trunk_posts': 434, ...}
Blender scene collected; writing package
WARNING GEO_SPLIT [3GRASS_terrain]: 90932 vertices split into 2 nodes (limit 65536)
...
HINT    TEX_PNG [bark.png]: PNG embedded; DDS with mipmaps is preferable for performance
...
{ "slug": "actx_mizzole_castagne", "length_m": 7386.5, ... }
Blender quit
```

Come leggerlo:

- `Centerline: 3701 samples`: un campione ogni 2 m, cioè circa 7,4 km;
- `WARNING GEO_SPLIT`: normale. Una mesh KN5 non può superare 65.536 vertici e l'esportatore
  la divide da solo;
- `HINT TEX_PNG` / `TEX_NPOT`: suggerimenti (texture PNG invece di DDS, dimensioni non potenza
  di 2). Non bloccano nulla;
- `WARNING SURF_NO_WALL` e `HINT HELPER_*`: avvisi generici del validatore, noti; le
  collisioni vere sono i nodi `1WALL_proxy`, vedi [10-verifica-e-qualita.md](10-verifica-e-qualita.md);
- un riepilogo JSON finale con lunghezza, quote, larghezze, numero di vertici e triangoli;
- una riga `Error: Not freed memory blocks: ...` dopo `Blender quit` è un messaggio di
  Blender alla chiusura, innocuo.

Se invece compare un `Traceback` e `$LASTEXITCODE` vale 2, la build è fallita: vedi il
paragrafo 12.

### Quanto dura

Non c'è un cronometro nello script. Dai tempi di creazione e ultima scrittura dei registri
del 4 dicembre 2026 (PC di sviluppo con GTX 1070, CPU e RAM non annotate):

| Build | Durata stimata |
|---|---|
| prime versioni senza vegetazione impostor (`build-final-scenery.log`) | ~1–2 minuti |
| tratto campione rifinito (`build-campione.log`) | ~8 minuti |
| percorso completo con impostor, orizzonte e collisioni (`build-full.log`) | ~10 minuti |

Sono **stime** dai timestamp dei file, non misure. La versione attuale (con recinzioni e
arredo, 5 dicembre) ha più geometria (472.140 triangoli contro 344.594): conta su 10 minuti o
poco più. La memoria richiesta è da verificare: la scena supera il milione di vertici, quindi
meglio avere almeno 8 GB di RAM liberi (stima).

## 9. Che cosa produce

Tutto finisce in `output_dir` (con il file d'esempio: `build\mizzole-castagne\`, esclusa da git):

| File o cartella | Contenuto |
|---|---|
| `actx_mizzole_castagne\` | **il pacchetto per Assetto Corsa**: `actx_mizzole_castagne.kn5` (~98 MB), `data\surfaces.ini`, `extension\ext_config.ini`, `ui\ui_track.json`, `ui\preview.png`, `ui\outline.png`, `map.png`, `ac_track_exporter.json` (manifest con le impronte SHA-256 di ogni file) |
| `actx_mizzole_castagne.blend` | la scena Blender completa, texture incluse ([08-progetto-blender.md](08-progetto-blender.md)) |
| `mizzole_castagne.centerline.json` | la linea centrale in metri locali, con larghezze a parte ([riga 431](../../scripts/build_real_road.py)); serve ai render di controllo. Il nome è fisso |
| `width-profile.local.json` | larghezza stimata a ogni campione e classe regionale usata |
| `build-summary.local.json` | riepilogo completo: lunghezza, dislivello, pendenze, statistiche di ogni fase, profilo altimetrico |

Se la cartella del pacchetto esiste già, viene **sostituita** solo se contiene il manifest
`ac_track_exporter.json` di questo strumento; una cartella con lo stesso nome ma creata da
altri non viene toccata ([package.py:121-129](../../src/ac_track_exporter/track/package.py)).

`preview.png`, `outline.png` e `map.png` sono segnaposto disegnati dalla carreggiata (elencati
in `placeholders` nel manifest). L'anteprima vera si mette al momento della release
(paragrafo 11).

## 10. Controlli rapidi

### 10.1 Il KN5 si rilegge?

Il comando `inspect` rilegge il file con il parser del progetto, senza Blender:

```powershell
.\.venv\Scripts\python.exe -m ac_track_exporter.cli inspect build\mizzole-castagne\actx_mizzole_castagne\actx_mizzole_castagne.kn5
```

Stampa versione (5), dimensione, numero di nodi, mesh, vertici e triangoli, l'elenco di
texture e materiali e l'albero dei nodi ([cli.py:31-48](../../src/ac_track_exporter/cli.py)).
Con `--json` lo stesso in formato JSON. Ordine di grandezza atteso: oltre un milione di
vertici e circa 470.000 triangoli; se esce un errore, il KN5 è danneggiato.

### 10.2 Il riepilogo è plausibile?

Apri `build\mizzole-castagne\build-summary.local.json` e controlla: `length_m` circa 7.387,
quote da circa 88 a circa 439 m, `width_min_m` 4,2 e `width_max_m` 9,75, `clipped_outer_terrain_samples` 0.

### 10.3 Viste dal KN5

[scripts/render_kn5_views.py](../../scripts/render_kn5_views.py) ricostruisce in Blender ciò
che il **gioco** riceverà (rileggendo il KN5, con UV e texture incorporate) e scatta delle
foto dal posto di guida. È il controllo che ha trovato il difetto dei "buchi blu"; i dettagli
sono in [10-verifica-e-qualita.md](10-verifica-e-qualita.md).

```powershell
& $blender --background build\mizzole-castagne\actx_mizzole_castagne.blend --python-exit-code 2 --python scripts\render_kn5_views.py -- --kn5 build\mizzole-castagne\actx_mizzole_castagne\actx_mizzole_castagne.kn5 --out build\viste --sample 30 400 1500:20 --aim 1122:0:18
```

- `--sample N[:yaw]`: telecamera sul campione N della linea centrale (un campione ogni ~2 m),
  girata di `yaw` gradi (positivo = sinistra);
- `--aim S:L[:B]`: telecamera B metri (22 di default) prima della progressiva S, puntata a L
  metri a sinistra del centro (negativo = destra);
- le immagini (`view-<N>-<yaw>.png`, `aim-<S>.png`) finiscono in `--out`; la linea centrale
  viene cercata accanto al `.blend` (oppure `--centerline <file>`).

Qui non serve `--factory-startup`: si apre il `.blend` della build. Il tempo dipende dalla
scheda video (EEVEE, 16 campioni, 1600×900): da qualche secondo a qualche decina di secondi
per immagine (stima, da verificare sul tuo PC).

## 11. Installare in Assetto Corsa

Lo strumento `install` copia il pacchetto in `content\tracks` con alcune protezioni
([install.py](../../src/ac_track_exporter/track/install.py)):

- accetta solo una destinazione che si chiami davvero `...\content\tracks`;
- non tocca mai una cartella con lo stesso nome che **non** contiene il suo manifest;
- se il tracciato è già installato da lui, lo sostituisce solo con `--overwrite`, dopo averlo
  **spostato** nella cartella di backup, che deve stare fuori da `content\tracks`
  (altrimenti il gioco la vedrebbe come un tracciato in più);
- senza `--apply` non cambia nulla: mostra soltanto il piano.

### 11.1 Il gioco deve essere chiuso

```powershell
Get-Process acs -ErrorAction SilentlyContinue
```

Se compare una riga, Assetto Corsa è in esecuzione: chiudilo e ripeti. Non installare mai
mentre il gioco gira (il KN5 è aperto e la copia fallirebbe a metà o, peggio, il gioco
leggerebbe file incompleti). È prudente chiudere anche Content Manager.

### 11.2 Prova a secco

```powershell
.\.venv\Scripts\python.exe -m ac_track_exporter.cli install build\mizzole-castagne\actx_mizzole_castagne --tracks-dir "<cartella AC>\content\tracks" --backup-dir ac_backups --overwrite
```

Esempio di risposta:

```text
PLAN   move <cartella AC>\content\tracks\actx_mizzole_castagne -> <repository>\ac_backups\actx_mizzole_castagne-20261205-103512
PLAN   copy <repository>\build\mizzole-castagne\actx_mizzole_castagne -> <cartella AC>\content\tracks\actx_mizzole_castagne
dry run: nothing changed. Re-run with --apply to install.
```

La riga `move` compare solo se una versione precedente è già installata. `--backup-dir ac_backups`
è relativo alla cartella corrente (la radice del repository); `ac_backups/` è esclusa da git.

### 11.3 Installazione vera

```powershell
.\.venv\Scripts\python.exe -m ac_track_exporter.cli install build\mizzole-castagne\actx_mizzole_castagne --tracks-dir "<cartella AC>\content\tracks" --backup-dir ac_backups --overwrite --apply
```

Le righe iniziano con `DONE`. La copia avviene prima in una cartella temporanea
`.actx_mizzole_castagne.installing` accanto alla destinazione e poi viene rinominata: se
qualcosa va storto, la versione precedente viene rimessa al suo posto.

### 11.4 Verificare la copia

```powershell
Get-FileHash build\mizzole-castagne\actx_mizzole_castagne\actx_mizzole_castagne.kn5 -Algorithm SHA256
```

```powershell
Get-FileHash "<cartella AC>\content\tracks\actx_mizzole_castagne\actx_mizzole_castagne.kn5" -Algorithm SHA256
```

Le due impronte devono coincidere. Per un controllo completo confronta anche gli altri file
con i valori elencati nel manifest `ac_track_exporter.json`.

### 11.5 Tornare alla versione precedente

Non c'è un comando di ripristino: si fa a mano, a gioco chiuso. Il backup è in
`ac_backups\actx_mizzole_castagne-AAAAMMGG-HHMMSS`.

```powershell
Move-Item "<cartella AC>\content\tracks\actx_mizzole_castagne" "ac_backups\actx_mizzole_castagne-scartata"
```

```powershell
Move-Item "ac_backups\actx_mizzole_castagne-AAAAMMGG-HHMMSS" "<cartella AC>\content\tracks\actx_mizzole_castagne"
```

Così non si cancella niente: la versione scartata resta in `ac_backups` finché non decidi tu.

### 11.6 Con Content Manager

In alternativa all'installatore puoi creare lo zip di release (paragrafo 12) e trascinarlo
sulla finestra di Content Manager, come descritto in [release/LEGGIMI.md](../../release/LEGGIMI.md).

## 12. Creare gli zip di release

Il rilascio si fa in due passi.

**1. Copia pulita del `.blend`.** Blender scrive nel file percorsi locali: la cartella in cui
il file è salvato, quella temporanea da cui sono state caricate le immagini incorporate e la
cartella Documenti dell'utente. [scripts/clean_blend_for_release.py](../../scripts/clean_blend_for_release.py)
carica solo i dati, riscrive quei percorsi come relativi neutri, cancella quelli che restano,
controlla che il file si riapra e fallisce se trova ancora uno dei testi indicati con
`--forbid`. Va salvata in una cartella dal percorso neutro: il modo più semplice è una lettera
di unità temporanea creata con `subst` (qui `X:`, puntata su una cartella vuota a scelta).

```powershell
subst X: <cartella vuota>
```

```powershell
blender --background --factory-startup --python-exit-code 2 --python scripts\clean_blend_for_release.py -- --input build\mizzole-castagne\actx_mizzole_castagne.blend --out X:\actx_mizzole_castagne.blend --forbid <nome utente> "Users\" "AppData"
```

```powershell
Copy-Item build\mizzole-castagne\mizzole_castagne.centerline.json X:\
```

**2. Gli zip.** [scripts/make_release.py](../../scripts/make_release.py) è Python puro (niente
Blender) e non modifica la cartella di build: lavora su una copia temporanea. `--notice`
copia `ATTRIBUZIONI.md` dentro la cartella del tracciato, come chiedono le licenze dei dati.

```powershell
.\.venv\Scripts\python.exe scripts\make_release.py --package build\mizzole-castagne\actx_mizzole_castagne --blend X:\actx_mizzole_castagne.blend --preview build\viste\view-3200-0.png --notice ATTRIBUZIONI.md --out release
```

Alla fine `subst X: /D` toglie l'unità temporanea.

**Immagini.** Blender scrive nei metadati di ogni render il percorso del `.blend` (con il
nome della cartella utente). `make_release.py` li toglie da solo dall'anteprima; per ogni
altra immagine da pubblicare (render del manuale, texture cotte) si usa
[scripts/strip_image_metadata.py](../../scripts/strip_image_metadata.py), che elimina solo i
blocchi di testo e lascia intatti i pixel:

```powershell
.\.venv\Scripts\python.exe scripts\strip_image_metadata.py assets docs\manuale\img
```

Produce:

| File | Contenuto |
|---|---|
| `release\actx_mizzole_castagne.zip` | una sola cartella `actx_mizzole_castagne\` pronta per `content\tracks`; se hai dato `--preview`, `ui\preview.png` è sostituita da quell'immagine (deve essere un PNG vero) e il manifest viene riscritto con le nuove impronte |
| `release\blender\actx_mizzole_castagne.blend.zip` | il `.blend` e il `*.centerline.json` che gli sta accanto (serve a `render_kn5_views.py`) |
| `release\SHA256SUMS.txt` | impronte SHA-256 dei due zip |

Al termine stampa le dimensioni; per riferimento [release/LEGGIMI.md](../../release/LEGGIMI.md)
indica circa 67 MB e 57 MB. Controllo:

```powershell
Get-FileHash release\actx_mizzole_castagne.zip -Algorithm SHA256
```

Il valore deve coincidere con la riga di `SHA256SUMS.txt`.

**Limiti di GitHub.** Un `git push` rifiuta i file oltre 100 MB e avvisa sopra i 50 MB. Il
KN5 da solo è circa 98 MB: è il motivo per cui `*.kn5` è escluso da git ([.gitignore](../../.gitignore))
e si pubblica solo lo zip compresso. Se una build futura facesse crescere uno zip oltre i
100 MB, le strade sono: allegarlo a una **GitHub Release** (limite per file molto più alto),
oppure usare Git LFS. Non forzare mai il push di un file troppo grande: resterebbe nella
cronologia.

## 13. I file di supporto per Windows

Nella radice del repository ci sono alcuni file nati durante il passaggio da Linux a Windows
(3 dicembre 2026). Stato verificato il 5 dicembre 2026:

| File | Stato | Note |
|---|---|---|
| [windows.ps1](../../windows.ps1) | **funziona solo dopo una configurazione** | legge `windows.local.json`, che è escluso da git (`*.local.json`) e quindi **non c'è** in un clone: va creato a mano con le chiavi `blender`, `blender_user_resources` e `tracks_dir` (percorsi assoluti). I comandi `Info`, `Test`, `Demo`, `Osm`, `Scene`, `Addon`, `Plan` e `Blender` riguardano il circuito demo e la strada sintetica e sono ancora validi. `RealRoad` apre `build\mizzole-castagne\actx_mizzole_castagne.blend`, che è proprio il file prodotto dal progetto d'esempio. **`BuildRealRoad` è superato**: usa `build\mizzole-castagne\project.local.json` (un file locale che non esiste in un clone) e non passa `--factory-startup`; usa il comando del paragrafo 8 |
| [AVVIA.cmd](../../AVVIA.cmd) | valido, con la stessa condizione | menu a doppio clic che richiama `windows.ps1` (demo, test, piano di installazione, apertura del `.blend` di Mizzole) |
| [APRI_MIZZOLE_CASTAGNE.cmd](../../APRI_MIZZOLE_CASTAGNE.cmd) | valido, con la stessa condizione | apre il `.blend` della build in Blender (`windows.ps1 -Task RealRoad`); il file esiste solo dopo una build |
| [LEGGIMI-WINDOWS.txt](../../LEGGIMI-WINDOWS.txt) | **superato** | descrive la copia trasferita da Linux, il Python del PC di sviluppo, l'installazione della demo e lo stato dei test del 3 dicembre. Non parla della strada reale. Utile solo come cronaca |
| [requirements-windows.txt](../../requirements-windows.txt) | valido | versioni esatte degli strumenti di sviluppo (vedi paragrafo 4) |
| [docs/handoff-windows.md](../handoff-windows.md) | **storico** | il prompt usato per passare il lavoro da Linux a Windows: cita Blender 5.2.2, 172 test, "strada piatta senza quote", nessuna prova in gioco. Oggi non descrive più lo stato del progetto |

Questo capitolo non dipende da nessuno di questi file.

## 14. Risoluzione dei problemi

| Sintomo | Causa probabile | Rimedio |
|---|---|---|
| `& : The term '...blender.exe' is not recognized` oppure `Blender non trovato` | percorso di Blender sbagliato o variabile `$blender` persa (nuova finestra PowerShell) | ricontrolla il percorso con `Test-Path $blender`; reimposta la variabile; metti il percorso tra virgolette se contiene spazi |
| Blender parte ma esce subito con `$LASTEXITCODE` 2 e un `Traceback` | errore nello script: leggi l'ultima riga del traceback | vedi le righe seguenti |
| `ModuleNotFoundError: No module named 'ac_track_exporter'` dentro Blender | lo script è stato copiato fuori dal repository | lancialo da `scripts\` del repository: [_bootstrap.py](../../scripts/_bootstrap.py) aggiunge `src\` partendo dalla posizione dello script |
| `UnicodeEncodeError: 'charmap' codec can't encode character` | console in cp1252 | `$env:PYTHONUTF8 = "1"` e rilancia |
| caratteri strani (`Â©`, `Ã¨`) nei log o nei file letti con `Get-Content` | file UTF-8 letto come ANSI da PowerShell 5.1 | è solo la visualizzazione: usa `Get-Content -Encoding UTF8` |
| `FileNotFoundError: ...route.json` (o `regional-roads.geojson`) | `source_dir` sbagliato o file mancante | ricorda che `source_dir` è relativo al **file di progetto**; controlla [track-sources/README.md](../../track-sources/README.md) e [04-dati-e-fonti.md](04-dati-e-fonti.md) |
| `TerrainError: no terrain grids supplied` | cartella `dtm\` vuota o assente | servono i file `*.asc` del DTM (vedi capitolo 04) |
| `TerrainError: NoData or missing terrain coverage at X, Y` | un punto della strada, o del terreno entro ~6 m dal bordo, cade fuori dalle tessere DTM o su un valore NoData ([build_real_road.py:95-100, 219-227](../../scripts/build_real_road.py)) | manca una tessera: le coordinate X, Y sono in EPSG:7795 (Veneto Fuso 12), usale per capire quale. Il terreno lontano invece viene solo tagliato, senza errore |
| `TerrainError: terrain tiles have different cell sizes` / `do not share an aligned grid` | tessere DTM di risoluzione o origine diverse | usa tessere dello stesso prodotto (tutte 5 m) |
| `ValueError: Guardrail library is missing a requested profile` | `moduli-bordo-strada.blend` mancante o senza l'oggetto richiesto | rimettilo nella cartella sorgente |
| `FileExistsError: ... was not produced by this tool; refusing` | in `output_dir` c'è già una cartella con lo slug, non creata da questo strumento | cambia `output_dir` o sposta quella cartella |
| il tracciato esce senza erba CSP, pioggia regolata e luci | slug diverso da `actx_mizzole_castagne` | è il comportamento previsto ([riga 412](../../scripts/build_real_road.py)) |
| `error: ... is not a '<AC>/content/tracks' directory` durante `install` | `--tracks-dir` non termina con `content\tracks` | indica esattamente quella cartella |
| `error: ... exists and was not installed by this tool; refusing` | in `content\tracks` c'è una cartella con lo stesso nome installata a mano (senza manifest) | spostala tu a mano in un backup, poi ripeti |
| `error: leftover staging folder ...` | un'installazione precedente si è interrotta | a gioco chiuso, controlla e rimuovi a mano la cartella `.actx_mizzole_castagne.installing` |
| `PermissionError` / `[WinError 32]` durante `install --apply` | Assetto Corsa o Content Manager hanno il KN5 aperto | chiudili (`Get-Process acs`) e ripeti |
| `git push` rifiutato: `File ... exceeds GitHub's file size limit of 100.00 MB` | stai versionando un KN5 o uno zip troppo grande | rimuovilo dal commit; pubblica gli zip come GitHub Release o con Git LFS (paragrafo 12) |
| il risultato è molto più "spoglio" del previsto, senza errori | mancano file in `assets/` (vegetazione, recinzioni, texture) | le fasi relative vengono saltate in silenzio: controlla le statistiche nel riepilogo (es. `"vegetation": {"skipped": "assets/vegetation missing"}`) |

## 15. Correggere in gioco le "dune" di una salita o di una discesa

Il DTM a 5 m può lasciare nel profilo onde di pendenza lunghe 30–40 m: in salita la pendenza
passa per esempio da 2 % a 9 % e di nuovo a 3 %, mentre la strada vera sale regolare. In
gioco si sentono come dune. Sono troppo larghe per `repair_bumps` (che corregge solo i
raggi verticali sotto 100 m) e non vanno tolte levigando tutto il profilo, perché
cambierebbero anche le pendenze vere. Si correggono **tratto per tratto**, solo dove chi
guida le sente, seguendo sempre lo stesso giro.

### 15.1 In gioco: due screenshot da fermo

1. Pratica: guida fino a **dove iniziano le dune**, **fermati** e premi **F8**.
2. Prosegui fino a **dove finiscono**, **fermati** e premi di nuovo **F8**.
3. Esci dalla sessione: il replay temporaneo viene salvato all'uscita.

Il verso non conta: in discesa il primo screenshot è in alto e il secondo in basso, e il
tratto diventa una discesa continua. Fermarsi serve allo script per verificare che l'ora
dello screenshot corrisponda davvero a quel punto del replay.

### 15.2 Trovare i metri dal replay

```powershell
.venv\Scripts\python.exe scripts\locate_screenshots.py --last 2
```

[locate_screenshots.py](../../scripts/locate_screenshots.py) legge l'ultimo replay in
`Documenti\Assetto Corsa\replay\temp` e gli ultimi due screenshot in `screens\`, e stampa la
progressiva (metri dalla partenza) di ciascuno e la riga da copiare nel file di progetto:

```text
...-9-44-8.jpg: 09:44:08 -> 510 m from the start, height 2.2 m  (car stopped)
...-9-44-29.jpg: 09:44:29 -> 664 m from the start, height 9.8 m  (car stopped)

project file: "continuous_grade_m": [[510, 664]]  (climb as driven)
```

Se compare `car MOVING`, l'ora non corrisponde: rifai gli screenshot da fermo. Per indicare
file precisi: `scripts\locate_screenshots.py --replay <file.acreplay> <shot1.jpg> <shot2.jpg>`.

Come funziona: il replay (formato `.acreplay` v16, non documentato da Kunos) registra 30
posizioni al secondo. Lo script trova i record riconoscendo le posizioni che cadono sulla
linea centrale, e allinea i fotogrammi all'orologio con l'ora di salvataggio scritta nel
nome del replay. Usa la linea centrale `build\<strada>\*.centerline.json`, che deve essere
quella della versione installata.

### 15.3 Controllare il profilo prima di correggere

Conviene guardare la pendenza ogni 2 m nel tratto (dalla linea centrale). Le dune si
riconoscono perché la pendenza oscilla avanti e indietro ogni 30–40 m; in un tornante,
invece, cambia davvero e una volta sola. A Mizzole, tra 510 e 664 m, la pendenza andava
3,4 → 2,1 → 5,3 → 1,8 → 7,5 → 3,3 → 9,3 → 5,6 → 8,4 %.

### 15.4 Correggere, ricostruire, installare

1. Aggiungi il tratto al file di progetto; più tratti si mettono in fila:

   ```json
   "continuous_grade_m": [[510, 664], [2120, 2200]]
   ```

2. Ricostruisci (paragrafo 8). Nel log compare `Continuous-grade stretches: [...]` e la
   linea centrale riporta la lista nel campo `continuous_grade_m`.
3. Installa con prova a secco, backup e controllo dell'hash (paragrafo 11).
4. Riprova il tratto in gioco.

Che cosa fa la correzione
([centerline.py, `continuous_grade`](../../src/ac_track_exporter/geo/centerline.py)): dentro
il tratto il profilo diventa una sola curva cubica (Hermite) che **mantiene quota e
pendenza ai due estremi**, così l'attacco e l'uscita non cambiano; fuori dal tratto il
profilo resta identico al bit. È applicata dopo `repair_bumps`. A Mizzole, su 510–664 m,
la pendenza ora sale da 3,5 % a 5,5 % e torna a 4,9 %; la quota si sposta al massimo di
circa 1 m a metà tratto.

Per tornare indietro basta togliere il tratto dalla lista e ricostruire, oppure reinstallare
il backup (paragrafo 11.5).

### 15.5 Pianoro e discesa che il DTM non vede

A volte chi guida sa che la strada scende, ma il DTM lì è piatto: livellare non basta, la
discesa va imposta. Caso di Mizzole, da tre screenshot in gioco (F8 da fermo, come in
15.1, con `locate_screenshots.py --last 3`): a 682 m inizia un pianoro, a 724 m la strada
deve cominciare a scendere e a 798 m la discesa è ancora in corso. Il DTM dava 10,03 m a
724 e 10,05 m a 798: nessuna discesa.

1. Il pianoro è un tratto normale di `continuous_grade_m` (una sola curva fra le quote
   misurate ai due estremi).
2. La discesa va in `forced_grade_m` come `[da, a, pendenza_%, ricongiungimento]`:

   ```json
   "continuous_grade_m": [[510, 664], [682, 724]],
   "forced_grade_m": [[724, 798, -1.5, 880]]
   ```

3. Ricostruisci, installa e riprova come in 15.4. La linea centrale riporta la lista nel
   campo `forced_grade_m`.

Che cosa fa ([centerline.py, `forced_grade`](../../src/ac_track_exporter/geo/centerline.py)),
dopo `continuous_grade`: da `da` (quota e pendenza invariate) una curva di Hermite porta la
strada ad `a` alla quota `quota(da) + pendenza × lunghezza`, arrivando con quella pendenza;
una seconda curva la riporta alla quota e alla pendenza misurate a `ricongiungimento`. Fuori
da `da`–`ricongiungimento` il profilo non cambia. A Mizzole: 10,03 m a 724, 9,57 a 760,
8,92 a 798, poi ritorno alle quote reali a 880 m con pendenza massima +3 %.

Usala solo dove chi guida conosce la strada meglio del DTM: sposta quote reali. Scegli
`ricongiungimento` abbastanza lontano da non creare un gradino (la build si ferma se un
tratto esce dalla strada o se `da < a < ricongiungimento` non vale).

Prossimi passi: per guidare e valutare il risultato vedi
[10-verifica-e-qualita.md](10-verifica-e-qualita.md); per modificare la scena in Blender
[08-progetto-blender.md](08-progetto-blender.md); per costruire un'altra strada
[06-replicare-un-altro-tracciato.md](06-replicare-un-altro-tracciato.md).
