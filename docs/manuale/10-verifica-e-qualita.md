# 10. Verifica e qualità

Come si controlla che il tracciato sia scritto bene, che cosa dicono i test e dove finisce
quello che i test possono dimostrare. I risultati riportati sono stati ottenuti il
**5 dicembre 2026** su Windows 10, Python 3.12.16, pytest 9.2.0, Ruff 0.17.6, mypy 2.4.1 e
Blender 4.5.9 LTS portable.

> **Principio.** Test verdi significano che il programma scrive ciò che intende scrivere,
> secondo la nostra lettura del formato KN5. **Non** significano che Assetto Corsa lo mostri
> come previsto. L'ultima parola spetta alla prova in gioco (§10.7). Lo dice per primo
> [docs/testing-strategy.md](../testing-strategy.md).

## 10.1 Mappa dei controlli

| Livello | Dove | Che cosa dimostra | Serve Blender? |
|---|---|---|---|
| Unit test | [tests/unit/](../../tests/unit/) | ogni modulo Python puro fa la cosa giusta su casi piccoli | no |
| Integrazione | [tests/integration/](../../tests/integration/) | pacchetto completo, rilettura del KN5, CLI, pipeline OSM | no (salvo un test) |
| Golden | [tests/golden/](../../tests/golden/) | il KN5 della demo è identico, byte per byte, a quello di riferimento | no |
| Test in Blender | [tests/blender/run_blender_tests.py](../../tests/blender/run_blender_tests.py) | l'adapter legge la scena senza modificarla e dà lo stesso risultato del percorso puro | sì |
| Lint e tipi | Ruff e mypy, configurati in [pyproject.toml](../../pyproject.toml) | stile, errori comuni, tipi statici | no |
| Validazione all'export | [validation/rules.py](../../src/ac_track_exporter/validation/rules.py) | la scena rispetta le regole di AC (helper, superfici, mesh, texture) | durante l'export |
| Controlli visivi | script `scan_*` e `render_*` in [scripts/](../../scripts/) | niente cielo attraverso la scenografia; il KN5 ha l'aspetto atteso | sì |
| Prova in gioco | Assetto Corsa + CSP, in VR | il tracciato funziona davvero | AC |

## 10.2 La suite di test

### Unit test (18 file, 199 test)

| File | Test | Copre |
|---|---:|---|
| `test_binary.py` | 22 | interi e float little-endian, bool, stringhe UTF-8, rifiuto di valori fuori intervallo e NaN |
| `test_writer.py` | 16 | header, texture, materiali, nodi, vertici, bounding sphere, determinismo; byte attesi costruiti a mano |
| `test_reader.py` | 7 | rilettura strutturale, KN5 v6, magic errato, file troncati, byte in coda |
| `test_coords.py` | 11 | conversione degli assi Blender → AC, UV, matrici |
| `test_geometry.py` | 8 | deduplicazione, multi-materiale `_SUB`, divisione oltre 65 536 vertici |
| `test_track_files.py` | 15 | nomi fisici, `surfaces.ini` (senza `WALL`), `ui_track.json`, PNG |
| `test_validation.py` | 11 | ogni requisito mancante produce l'errore atteso |
| `test_install.py` | 8 | destinazione non `content/tracks` rifiutata, dry-run, backup, cartelle altrui intoccabili |
| `test_config.py` | 8 | `ac_track.json`: chiavi sconosciute rifiutate, superfici personalizzate |
| `test_geo_projection.py` | 10 | proiezione Transverse Mercator, valori geodetici di riferimento |
| `test_geo_osm.py` | 11 | lettura OSM XML/JSON, query Overpass con server finto (nessuna rete) |
| `test_geo_route.py` | 14 | concatenazione delle way, taglio, inversione, diramazioni |
| `test_geo_centerline.py` | 14 | linea centrale: lunghezza, estremi, levigatura, correzione locale delle buche del profilo |
| `test_dtm.py` | 5 | griglie DTM ASCII: orientamento, interpolazione, giunzioni tra tessere, NODATA |
| `test_road_builder.py` | 9 | strada generata: normali, barriere, larghezza, orientamento dello start |
| `test_road_markings.py` | 9 | segnaletica da rilievo: tratteggi, doppia linea, attraversamenti, coerenza del JSON, atlante dell'arredo |
| `test_sample_textures.py` | 16 | texture del tratto campione: deterministiche, piccole, alpha binario |
| `test_vegetation_assets.py` | 7 | impostor della vegetazione: PNG piccoli e potenze di due, nota di licenza presente |

### Integrazione (4 file, 12 test)

| File | Test | Copre |
|---|---:|---|
| `test_demo_package.py` | 6 | cartella del tracciato demo e rilettura; `--replace` obbligatorio; cartella estranea mai sostituita; errori che fermano l'export prima di scrivere; CLI `demo`, `inspect`, `install` in dry-run |
| `test_golden.py` | 3 | struttura e byte del golden; il golden contiene solo texture e shader del progetto |
| `test_osm_pipeline.py` | 2 | dalla fixture OSM sintetica al pacchetto, via CLI; selezione di way sbagliata |
| `test_blender_headless.py` | 1 | lancia il runner Blender (§10.3); **saltato** se non trova Blender |

### Fixture

[tests/fixtures/](../../tests/fixtures/) contiene `synthetic_road.osm` (strada inventata di
~1 km, way 101–103) e `ac_track.valid.json` (configurazione di esempio);
[conftest.py](../../tests/conftest.py) costruisce il documento minimo (un triangolo e un
helper). I test non toccano mai un'installazione reale di Assetto Corsa.

### Test dentro Blender

[run_blender_tests.py](../../tests/blender/run_blender_tests.py) costruisce in Blender la scena
demo e una strada dalla fixture OSM, e fa **19 controlli**: nessun errore dell'adapter; scena
invariata dopo raccolta ed export; triangoli, materiali, posizioni e **UV** uguali al percorso
Python puro (quest'ultimo controllo è stato aggiunto con la correzione del 5 dicembre e falliva
prima); helper e matrici uguali; normali della strada verso l'alto; KN5 riletto; registrazione
dell'add-on e operatori `validate` ed `export`; raccordo esatto fra terreno e banchine.

## 10.3 Come si eseguono

Dalla cartella del repository, con l'ambiente virtuale:

```powershell
# test Python (unit + integrazione); pytest legge testpaths e pythonpath da pyproject.toml
.\.venv\Scripts\python.exe -m pytest
# escludendo il test che richiede Blender
.\.venv\Scripts\python.exe -m pytest -m "not blender"
# se la cartella temporanea di sistema non è scrivibile (sandbox), indicane un'altra
.\.venv\Scripts\python.exe -m pytest --basetemp "$env:TEMP\actx-pytest"
# stile ed errori comuni (regole E, F, W, I, B, UP, BLE; righe fino a 120)
.\.venv\Scripts\python.exe -m ruff check .
# tipi: modalità strict su src/ac_track_exporter, add-on escluso
.\.venv\Scripts\python.exe -m mypy
```

Per includere il test Blender in pytest basta indicare l'eseguibile:

```powershell
$env:ACTX_BLENDER = "<cartella di Blender 4.5>\blender.exe"
.\.venv\Scripts\python.exe -m pytest
```

Oppure il runner da solo, con output dettagliato (una riga `PASS`/`FAIL` per controllo; serve
una cartella di uscita, che verrà riempita con i pacchetti di prova):

```powershell
& $env:ACTX_BLENDER --background --factory-startup --python-exit-code 2 `
    --python tests\blender\run_blender_tests.py -- "$env:TEMP\actx-blender-tests"
```

Non dimenticare il `--` prima della cartella: senza, Blender interpreta gli argomenti a modo
suo. (La cartella `--background/` nella radice del repository, ignorata da git, è con ogni
probabilità il residuo di un lancio sbagliato di questo tipo.)

`windows.ps1 Test` esegue in sequenza pytest, Ruff e mypy e si ferma al primo comando che
fallisce: con l'avviso Ruff attuale (sotto) mypy non viene raggiunto.

## 10.4 Risultati attuali

| Controllo | Esito il 5/12/2026 | Tempo |
|---|---|---:|
| `pytest` senza Blender | **212 passati, 1 saltato** (`test_blender_headless`: Blender non trovato) | 10 s |
| `pytest` con `ACTX_BLENDER` | **213 passati** | 12,5 s |
| Runner Blender (4.5.9 LTS) | **19 PASS, 0 failure(s)** | ~3 s |
| `ruff check .` | **1 errore**: B007 in [vine_texture.py](../../src/ac_track_exporter/track/vine_texture.py) riga 26, variabile di ciclo `j` non usata | — |
| `mypy` | **Success: no issues found in 58 source files** | — |

L'avviso Ruff è noto e innocuo (va rinominata la variabile in `_j`); compare in tutti i
rapporti di prova dal 4 dicembre. I conteggi crescono nel tempo: 172 test il 3 dicembre,
179/194/201 il 4, 210 + 1 il 5 dicembre, 212 + 1 dopo la correzione delle buche.

## 10.5 I file golden

[tests/golden/actx_demo_ring.kn5](../../tests/golden/actx_demo_ring.kn5) è il KN5 del circuito
demo (41 327 byte, KN5 v5, 582 vertici, 290 triangoli, SHA-256 `266d4a99…7276a8`), generato
**solo** dal progetto. Accanto c'è `actx_demo_ring.summary.json` con struttura, conteggi,
materiali e impronta. [test_golden.py](../../tests/integration/test_golden.py) riscrive la demo
e controlla:

1. che la **struttura** coincida con il riepilogo;
2. che i **byte** coincidano (SHA-256);
3. che il file contenga solo le texture `road.png`, `grass.png`, `wall.png` e shader `ksPerPixel`.

Se cambi il writer **di proposito**, rigenera con
[update_golden.py](../../scripts/update_golden.py) e scrivi il motivo in
[CHANGELOG.md](../../CHANGELOG.md):

```powershell
.\.venv\Scripts\python.exe scripts\update_golden.py
```

Se invece il test dei byte fallisce e quello della struttura passa, senza che tu abbia toccato
il writer, il sospetto è una differenza di arrotondamento di `math.cos` fra piattaforme: va
capito, non rigenerato alla cieca ([ADR 0008](../decisions/0008-golden-file-testing.md)). Oggi
il golden, nato su Linux, passa identico anche su Windows con Python 3.12.

Il golden protegge il **writer**, non il tracciato di Mizzole: la build reale dipende da dati
geografici locali e non ha un test automatico di non regressione.

## 10.6 La validazione al momento dell'export

Ogni export (build, add-on, `blender_export.py`, CLI) passa da
[pipeline.py](../../src/ac_track_exporter/pipeline.py): validazione, poi scrittura, poi
rilettura del KN5 appena scritto (`SELFCHECK`: i conteggi di texture, materiali e nodi devono
tornare). L'elenco completo dei codici è in [docs/validation-rules.md](../validation-rules.md).

| Gravità | Effetto | Esempi |
|---|---|---|
| **ERROR** | export fermato, nessun file scritto | `HELPER_START_MISSING`, `HELPER_PIT_MISSING`, `HELPER_TIME_MISSING`/`_UNPAIRED`, `HELPER_AB_UNPAIRED`, `HELPER_IS_MESH`, `SURF_NO_ROAD`, `SURF_UNKNOWN_KEY`, `MESH_NON_FINITE`, `MAT_NONE`, `TEX_SOURCE`, `TEX_FORMAT`, `META_SLUG`, `SELFCHECK` |
| **WARNING** | export eseguito, da controllare | `GEO_SPLIT` (mesh divisa oltre 65 536 vertici), `SURF_NO_WALL`, `HELPER_SCALED`, `UNIT_SCALE`, `NAME_CHARS`, `SCALE_TOO_LARGE` |
| **HINT** | suggerimento | `TEX_PNG` (meglio DDS con mipmap), `TEX_NPOT`, `HELPER_HOTLAP_MISSING`, `HELPER_ORIENTATION` |

Sulla build attuale l'esito tipico è **0 errori, 4 avvisi, 65 suggerimenti**:

- 4 × `GEO_SPLIT`: `CONTEXT_vines` e i tre `SCENERY_valley_woodland_*` vengono divisi in due nodi;
- 62 × `TEX_PNG` (tutte le texture sono PNG), 1 × `TEX_NPOT` (`vine.png`, 768×224),
  `HELPER_HOTLAP_MISSING` (sparisce dalla build del 6 dicembre 2026, che ha
  `AC_HOTLAP_START_0`) e `HELPER_ORIENTATION` (emesso sempre, per ricordare di controllare
  il verso dell'auto allo spawn).

Riesportando il `.blend` a mano senza configurazione compaiono invece 4 errori
`SURF_UNKNOWN_KEY` per la banchina `VERGE`: vedi
[08-progetto-blender.md](08-progetto-blender.md), §8.7.

## 10.7 Strumenti di controllo visivo

| Script | Guarda | Motore | Uscita | Quando usarlo |
|---|---|---|---|---|
| [scan_sky_holes.py](../../scripts/scan_sky_holes.py) | scena Blender | ray casting | `sky-holes.json` accanto al `.blend` | cercare punti in cui il cielo si vede *attraverso* la scenografia |
| [render_horizon_check.py](../../scripts/render_horizon_check.py) | scena Blender | Workbench, cielo magenta | `<prefisso>-<campione>-<direzione>.png` | panoramiche a 0/90/180/270° per vedere buchi sotto la linea delle colline |
| [render_sample_section.py](../../scripts/render_sample_section.py) | scena Blender | Cycles (GPU CUDA se c'è) | `campione-<prefisso>-<n>.png` | anteprime "belle" del tratto campione o, con `--at`, di tutto il percorso |
| [render_kn5_views.py](../../scripts/render_kn5_views.py) | **il KN5** riletto | EEVEE | `view-*.png`, `aim-*.png` nella cartella `--out` | vedere ciò che riceve il gioco; confronto con gli screenshot |

Più `ac-track-exporter inspect FILE.kn5 [--json]` (CLI), che stampa versione, nodi, mesh,
vertici, triangoli, texture, materiali e albero del KN5.

Note pratiche:

- `scan_sky_holes.py` lancia raggi dall'occhio del pilota (1,2 m sopra la linea centrale, ogni
  `--step` campioni, 360 azimut, 20 elevazioni), attraversando le facce viste da dietro come
  fa AC con il *back-face culling*. Esclude ritagli, fili e il proxy di collisione. Nel rapporto
  del 4 dicembre: 66 raggi "bucati" su circa 6,7 milioni, tutti radenti a spigoli di pali e di
  un muro;
- i tre script che lavorano sulla scena scrivono **accanto al `.blend`** e cercano lì
  `mizzole_castagne.centerline.json`: per non sporcare la build, lanciali su una copia;
- `render_kn5_views.py` è descritto con tutte le opzioni in
  [08-progetto-blender.md](08-progetto-blender.md), §8.9. Esempio:

```powershell
& $blender --background build\mizzole-castagne\campione\actx_mizzole_castagne.blend --python-exit-code 2 `
    --python scripts\render_kn5_views.py -- `
    --kn5 build\mizzole-castagne\campione\actx_mizzole_castagne\actx_mizzole_castagne.kn5 `
    --out "$env:TEMP\viste-kn5" --sample 60 --aim 1122:0:18
```

**La lezione del 4–5 dicembre.** Per un giorno e mezzo l'utente ha visto in VR "buchi azzurri",
sagome strane e asfalto "a piastrelle". Tutti i controlli offline (chiusura del terreno,
normali, winding, raggi, orizzonte magenta) erano puliti, perché guardavano la **scena
Blender** o il KN5 **senza texture**. Sono state fatte correzioni alla cieca (anello di chiusura
dell'orizzonte, giunzioni a T, configurazione RainFX) che non toccavano la causa. La causa vera
è emersa solo ricostruendo la geometria **dal KN5, con le texture**: nessuna UV del file era
giusta, al loro posto c'erano le prime due componenti della tangente (lettura di memoria
liberata dopo `calc_tangents()` in
[blender_adapter.py](../../src/ac_track_exporter/addon/blender_adapter.py)). Da allora
`render_kn5_views.py` è il primo strumento da usare quando qualcosa in gioco non torna.
Racconto completo in
[docs/test-reports/2026-12-04-surfaces-olives-walls.md](../test-reports/2026-12-04-surfaces-olives-walls.md)
e in [02-storia-e-metodo.md](02-storia-e-metodo.md).

## 10.8 Il ciclo di verifica in gioco

Il tracciato è provato dall'autore in **VR**, con **Custom Shaders Patch 0.2.7** e il meteo
**Sol**. Il ciclo è questo:

1. **Build** e controlli offline (§10.4, §10.6): 0 errori.
2. **Installazione** con la checklist del §10.9.
3. **Prova in gioco**: Pratica, un giro completo, attenzione a ciò che si vede in VR.
4. **Raccolta delle prove**, tutte sotto `Documenti\Assetto Corsa\`:
   - screenshot con **F8** (cartella `screens\`), possibilmente con meteo sereno;
   - `logs\log.txt` e `logs\custom_shaders_patch.log`;
   - `cfg\race.ini`, sezione `[WEATHER]`, per sapere con che meteo si è girato (la pioggia
     e RainFX cambiano molto l'aspetto delle superfici).
5. **Riproduzione**: la stessa inquadratura renderizzata (a) dalla scena Blender e (b) dalla
   geometria **ricostruita dal KN5** con `render_kn5_views.py` (`--sample` o `--aim` alla
   progressiva dello screenshot).
6. **Diagnosi** dal confronto:

| Blender | Vista dal KN5 | Screenshot | Dove cercare |
|---|---|---|---|
| giusta | sbagliata | come la vista KN5 | **esportatore** (writer, adapter): è stato il caso delle UV |
| sbagliata | sbagliata | come le altre due | **scena/build**: codice degli adapter o file di rilievo |
| giusta | giusta | diverso | **gioco**: CSP (`ext_config.ini`, RainFX, nebbia), shader, mipmap, distanza di vista |

7. **Correzione** nel codice o nei JSON, nuovo test se possibile, ricostruzione, nuovo giro.
   Per le **dune** di una salita o discesa (pendenza che ondeggia ogni 30–40 m) la procedura
   è fissa: screenshot da fermo all'inizio e alla fine, `scripts\locate_screenshots.py`,
   tratto in `continuous_grade_m` ([05](05-costruire-il-tracciato.md) §15).
8. **Rapporto** in [docs/test-reports/](../test-reports/), con data, versioni, esito e backup.

## 10.9 Checklist prima di installare

Usata a ogni installazione della build in `content\tracks` (i rapporti del 4–5 dicembre
riportano ogni volta "8 file verificati con SHA-256"):

1. **Build pulita**: 0 errori di validazione; pytest verde.
2. **Assetto Corsa chiuso**: il gioco (`acs.exe`) non deve essere in esecuzione, altrimenti la
   cartella del tracciato può essere bloccata. Content Manager è meglio chiuderlo. Controllo
   manuale, non automatico:

   ```powershell
   Get-Process acs, "Content Manager" -ErrorAction SilentlyContinue
   ```

   (nessuna riga = via libera; il nome del processo di Content Manager può variare, *da verificare*).
3. **Piano (dry-run)**, che non tocca nulla:

   ```powershell
   .\.venv\Scripts\python.exe -m ac_track_exporter.cli install build\mizzole-castagne\campione\actx_mizzole_castagne `
       --tracks-dir "<cartella di AC>\content\tracks" --backup-dir ac_backups
   ```

   Stampa righe `PLAN move …` (backup della versione precedente) e `PLAN copy …`.
4. **Installazione** con backup: stessa riga con `--overwrite --apply`. L'installatore
   ([install.py](../../src/ac_track_exporter/track/install.py)) accetta solo una cartella che si
   chiami `content\tracks`; rifiuta di sostituire cartelle senza il suo manifest o con un altro
   slug; mette il backup in `ac_backups\<slug>-AAAAMMGG-hhmmss`, fuori da `tracks` (altrimenti
   comparirebbe in gioco come un tracciato in più); copia prima in una cartella temporanea
   `.<slug>.installing` e, se qualcosa va storto, ripristina la versione precedente.
5. **Confronto SHA-256** fra la build e la copia installata:

   ```powershell
   $src = "build\mizzole-castagne\campione\actx_mizzole_castagne"
   $dst = "<cartella di AC>\content\tracks\actx_mizzole_castagne"
   $base = (Resolve-Path $src).Path
   Get-ChildItem $src -Recurse -File | ForEach-Object {
       $rel = $_.FullName.Substring($base.Length + 1)
       $other = Join-Path $dst $rel
       if (-not (Test-Path $other)) { "MANCA   $rel" }
       elseif ((Get-FileHash $_.FullName).Hash -eq (Get-FileHash $other).Hash) { "OK      $rel" }
       else { "DIVERSO $rel" }
   }
   ```

   Tutte le 8 righe devono essere `OK`. In più si può controllare la copia installata contro il
   proprio manifest `ac_track_exporter.json`, che contiene l'impronta di ogni altro file:

   ```powershell
   $m = Get-Content "$dst\ac_track_exporter.json" -Raw | ConvertFrom-Json
   $m.files.PSObject.Properties | ForEach-Object {
       $h = (Get-FileHash (Join-Path $dst $_.Name) -Algorithm SHA256).Hash.ToLower()
       "{0}  {1}" -f $(if ($h -eq $_.Value) { 'OK  ' } else { 'DIFF' }), $_.Name
   }
   ```

Chi installa dallo zip di release confronta invece lo zip con `SHA256SUMS.txt`
([release/LEGGIMI.md](../../release/LEGGIMI.md)). Dal pannello di Blender lo stesso
installatore si usa con *Install/Test in Assetto Corsa* (dry-run attivo di default).

## 10.10 Documenti di riferimento

[docs/testing-strategy.md](../testing-strategy.md) descrive comandi, unit test, round-trip,
golden, test Blender, il confronto (ancora da fare) con un KN5 prodotto da ksEditor e una
checklist in gioco di 16 punti pensata per il circuito demo (spawn, orientamento, texture,
grip, muri, cronometraggio, CSP attivo e disattivo). Alcune parti sono rimaste indietro rispetto
al codice: vedi §10.12.

I rapporti in [docs/test-reports/](../test-reports/), in ordine:

| Rapporto | In una riga |
|---|---|
| [2026-12-03-windows.txt](../test-reports/2026-12-03-windows.txt) | ambiente replicato su Windows (venv, Blender 4.5.9 portable, add-on), 172 test verdi, demo installata; prova in gioco ancora da fare |
| [2026-12-04-real-road-static-checks.md](../test-reports/2026-12-04-real-road-static-checks.md) | primi controlli offline della strada reale (333 036 triangoli, raccordo terreno-banchina sotto il mezzo millimetro, helper e portali) e prima installazione con verifica SHA-256 |
| [2026-12-04-sample-section.md](../test-reports/2026-12-04-sample-section.md) | rifinitura del tratto campione 40–520 m con anteprime Cycles prima/dopo; 194 test verdi, nessuna prova in gioco |
| [2026-12-04-full-route-impostors.md](../test-reports/2026-12-04-full-route-impostors.md) | vegetazione impostor su tutto il percorso, orizzonte chiuso, nuovi grip e collisioni `1WALL_proxy`; triangoli scesi a 344 594 |
| [2026-12-04-surfaces-olives-walls.md](../test-reports/2026-12-04-surfaces-olives-walls.md) | asfalto e prati senza piastrelle, ulivi, muri a secco; indagine sui "buchi azzurri" chiusa il 5/12 con la correzione delle UV; poi boschetti, recinzioni, arredo e segnaletica fino a 472 140 triangoli |

## 10.11 Limiti noti e questioni aperte

**Da verificare in gioco** (dai rapporti e da [release/LEGGIMI.md](../../release/LEGGIMI.md)):

- FPS in VR con ~472 000 triangoli e texture PNG senza mipmap (DDS sarebbe più leggero:
  avvisi `TEX_PNG`);
- aspetto di recinzioni, reti e sagome con *alpha to coverage* da vicino e da lontano;
- urti contro le pareti invisibili di recinzioni lontane (fino a 9 m), muri a secco e guardrail;
- cronometraggio A → B tra `AC_AB_START` e `AC_AB_FINISH`, Hotlap e allineamento della mappa
  con `data/map.ini` (generati dal 6 dicembre 2026);
- la cresta di chiusura dell'orizzonte con la nebbia di CSP.

**Limiti del tracciato**: larghezze stimate dalle classi regionali (×1,5), non misurate; niente
linea IA (`ai/fast_lane.ai`); semaforo statico; edifici schematici.

**Limiti della verifica**:

- il golden copre solo il writer sulla demo, non la build reale; la build di Mizzole non ha
  un test automatico di non regressione;
- i controlli `scan_*`/`render_*` sulla scena non vedono i difetti dell'esportazione: per
  quelli serve `render_kn5_views.py`;
- il confronto con un KN5 prodotto da ksEditor ([testing-strategy.md](../testing-strategy.md)
  §5) non è stato fatto;
- regole di validazione candidate ma non implementate: helper sopra una superficie guidabile,
  porte `AC_TIME`/`AC_AB` ai lati opposti, normali verso il basso, budget di triangoli
  ([validation-rules.md](../validation-rules.md)).

## 10.12 Documentazione e strumenti non allineati

Trovati scrivendo questo capitolo; da correggere quando capita:

- [testing-strategy.md](../testing-strategy.md): dice "Blender 4.2/4.5 LTS non ancora provati"
  e "golden verificato solo su Linux", ma il runner Blender passa su 4.5.9 e il golden è
  identico su Windows; la tabella degli unit test non elenca `test_dtm`, `test_road_markings`,
  `test_sample_textures`, `test_vegetation_assets`;
- [blender-data-model.md](../blender-data-model.md): dice che mesh visive e fisiche coincidono;
  oggi esiste la mesh di collisione invisibile `1WALL_proxy`;
- [coordinate-conversion.md](../coordinate-conversion.md) e
  [ADR 0014](../decisions/0014-real-road-joins-and-event.md): "+Y locale avanti" per gli
  helper, mentre la build ruota `AC_START_0`/`AC_PIT_0` di 180° (avanti = −Y in Blender);
- l'estensione in `dist/ac_track_exporter-0.1.0.zip` e quella installata nel profilo Blender
  del progetto sono **precedenti alla correzione delle UV**: vanno ricostruite
  ([08-progetto-blender.md](08-progetto-blender.md), §8.8);
- il pannello dell'add-on mostra ancora "Experimental: not verified in-game yet";
- `windows.ps1 RealRoad` (e `APRI_MIZZOLE_CASTAGNE.cmd`) apre
  `build/mizzole-castagne/actx_mizzole_castagne.blend`, una build del 4 dicembre, non quella
  corrente in `build/mizzole-castagne/campione/`;
- `windows.ps1 Test` si ferma su Ruff (B007) e non esegue mypy;
- alla chiusura di Blender con l'estensione caricata compare a volte "Not freed memory blocks"
  (rapporto del 3 dicembre), con codice di uscita 0: non indagato.
