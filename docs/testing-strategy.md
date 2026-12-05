# Strategia di test

> **Il superamento di unit test, round-trip e golden NON equivale alla compatibilità con
> Assetto Corsa.** Dimostra solo che scriviamo ciò che intendiamo scrivere, secondo la nostra
> lettura del formato. La compatibilità si dichiara solo dopo la §6, con esito registrato.

## Comandi

```bash
python -m pip install -e ".[dev]"     # oppure: usare PYTHONPATH=src
python -m pytest                      # unit + integration (+ Blender se presente)
python -m pytest -m "not blender"     # senza Blender
ruff check .
mypy                                  # strict su src/, add-on escluso
# Solo i check Blender, con output dettagliato:
blender --background --factory-startup --python-exit-code 2 \
    --python tests/blender/run_blender_tests.py -- /tmp/actx_out
```

Su Windows: `py -m pytest`; per Blender usare il percorso completo di `blender.exe`, oppure
impostare `ACTX_BLENDER` per il test wrapper.

## 1. Unit test (`tests/unit/`)

| File | Copre |
|---|---|
| `test_binary.py` | int/float little-endian, bool, stringhe UTF-8 con lunghezza in byte, rifiuto di valori fuori range e NaN, lettura troncata |
| `test_writer.py` | header, texture, materiali (depthMode int32), nodi, vertici e indici, bounding sphere, determinismo, errori su dati non validi. **I byte attesi sono costruiti a mano nel test** a partire da kn5-format.md, non dal writer |
| `test_reader.py` | round-trip strutturale, v6 con `extra`, magic errato, troncamento, byte in coda, marker CSP, classe di nodo sconosciuta |
| `test_coords.py` | conversione degli assi, mano, UV, matrici (traslazione in 12..14, coerenza con i punti), matrici non affini, normal matrix |
| `test_geometry.py` | deduplicazione, matrice mondo, specchiatura, multi-materiale `_SUB`, suddivisione per limite di vertici, bounding sphere |
| `test_track_files.py` | parsing dei nomi fisici, `surfaces.ini`, esclusione di WALL, `ui_track.json`, PNG (decodificabile con zlib, marcatore placeholder), rasterizzazione |
| `test_validation.py` | ogni requisito MVP mancante produce l'errore atteso |
| `test_install.py` | rifiuto di destinazioni non `content/tracks`, dry-run, nessuna sovrascrittura di cartelle altrui, conferma e backup, backup fuori da tracks, slug |
| `test_geo_projection.py` | valori geodetici di riferimento (arco di meridiano, UTM 32N), round trip < 1 mm, assi del frame locale |
| `test_geo_osm.py` | XML/JSON OSM, geometria inline, errori, query Overpass, download con server finto (nessuna rete) |
| `test_geo_route.py` | concatenazione di way disordinate e invertite, taglio, inversione, diramazioni, interruzioni, anello, larghezza |
| `test_geo_centerline.py` | lunghezza attesa, passaggio per i nodi, estremi fissi, levigatura che recupera R = 60 m con scostamento < 1 m, JSON |
| `test_road_builder.py` | validazione senza errori, normali verso l'alto, barriere rivolte alla strada, larghezza, orientamento dello start, anello |
| `test_config.py` | `ac_track.json`: chiavi sconosciute rifiutate, superfici personalizzate, fixture |

## 2. Round-trip strutturale

Il reader diagnostico (`kn5/reader.py`) è scritto in modo indipendente dal writer: percorre
i campi in sequenza e verifica il bool `0/1`, i conteggi plausibili e l'assenza di byte in coda.
`tests/integration/test_demo_package.py` confronta, tra modello in ingresso e file riletto:
numero di texture e materiali, gerarchia e nomi, numero di vertici e triangoli,
indici e indice di materiale per nodo. `pipeline.export_package` ripete un controllo
ridotto (self-check) a ogni export reale.

## 3. Golden test (`tests/golden/`)

- `actx_demo_ring.kn5` (≈ 41 KB): generato **solo** dal progetto (`scripts/update_golden.py`).
- `actx_demo_ring.summary.json`: struttura (albero, conteggi, materiali, sha256).
- `test_golden.py` confronta i byte (sha256) e la struttura.
- Se cambia intenzionalmente: rigenerare e spiegare il motivo in `CHANGELOG.md`.
- Rischio noto: `math.cos` può differire nell'ultimo bit tra librerie matematiche e
  piattaforme, cambiando l'hash. In quel caso il test strutturale passa e quello sui byte no.
  Va indagato, non rigenerato alla cieca. Verificato finora solo su Linux/CPython 3.14.

## 4. Test con Blender (`tests/blender/run_blender_tests.py`)

Eseguito con `blender --background --factory-startup`. Costruisce la scena demo con
`scripts/build_scene_blend.py` e verifica:
- nessun errore dall'adapter;
- **la scena non cambia** (oggetti, poligoni, vertici, trasformazioni, numero di datablock) dopo la raccolta e l'export;
- triangoli, materiali e **insieme delle posizioni** uguali al percorso Python puro;
- matrici degli helper uguali al percorso puro;
- normali della strada verso +Y in AC;
- export e rilettura del KN5;
- registrazione dell'add-on ed esecuzione degli operatori `validate` ed `export`.

Il numero di vertici può differire dal percorso puro perché le tangenti MikkTSpace di Blender
differiscono da quelle per triangolo: viene stampato come INFO, non verificato.

Esito registrato: **2026-12-01, Blender 5.2.2 LTS (Linux), 0 failure**.
Verificati lo stesso giorno: `blender --command extension validate/build` sul pacchetto e
`extension install-file` in una cartella utente temporanea (`BLENDER_USER_RESOURCES`), con
operatori `ac_track.*` registrati; export headless con `scripts/blender_export.py` (exit 0 su scena
valida, exit 1 con slug non valido).
Blender 4.2/4.5 LTS: non ancora provati.

## 5. Confronto con ksEditor (pendente, Windows + SDK)

1. Esportare da Blender in FBX la scena demo (`build_scene_blend.py --save demo.blend`).
2. Convertirla con ksEditor (SDK ufficiale), shader `ksPerPixel`, texture uguali.
3. `ac-track-exporter inspect ksEditor.kn5 --json` e confronto con il nostro file:
   versione, nome della radice, gerarchia, flag delle mesh, `layer`, `lodIn/lodOut`, ordine di vertici e indici,
   proprietà dei materiali.
4. Registrare le differenze in kn5-format.md §8. **Non** committare il KN5 di ksEditor
   (è un nostro modello, ma prodotto da uno strumento proprietario: tenerlo fuori dal repo per prudenza).

## 6. Checklist manuale in gioco (criterio di accettazione MVP)

Preparazione (Windows, AC originale aggiornato, Content Manager opzionale):
```bash
ac-track-exporter demo build/
ac-track-exporter install build/actx_demo_ring --tracks-dir "<AC>/content/tracks" --backup-dir backups/            # piano
ac-track-exporter install build/actx_demo_ring --tracks-dir "<AC>/content/tracks" --backup-dir backups/ --apply    # installa
```
Oppure da Blender: scena demo → Export KN5 → Install (disattivare "Dry run").

| # | Verifica | Atteso | Esito / data / versione AC / CSP |
|---|---|---|---|
| 1 | Il circuito compare nel menu di AC (launcher Kunos) | "ACTX Demo Ring" con preview placeholder | ☐ |
| 2 | Il circuito compare in Content Manager | idem, senza errori nella scheda | ☐ |
| 3 | Si avvia una sessione **Practice** (auto Kunos di base, es. Abarth 500) | caricamento senza crash | ☐ |
| 4 | Log: `Documents/Assetto Corsa/logs/log.txt` | nessun errore relativo a `actx_demo_ring`, surfaces, KN5 | ☐ |
| 5 | Spawn in `AC_START_0` / box in `AC_PIT_0` | auto sulla strada, non sotto né in aria | ☐ |
| 6 | **Orientamento** dell'auto allo spawn | rivolta in senso antiorario visto dall'alto (H-ORIENT) | ☐ |
| 7 | Texture | asfalto grigio, erba verde, muri a strisce rosse e bianche, non capovolte | ☐ |
| 8 | Facce visibili | nessuna faccia mancante (winding), muri visibili dal lato della pista | ☐ |
| 9 | Strada guidabile con grip | accelerazione e frenata normali | ☐ |
| 10 | Erba | meno grip, rallentamento, suono dell'erba | ☐ |
| 11 | Muri | collisione solida, l'auto non li attraversa | ☐ |
| 12 | Cronometraggio | il tempo sul giro si registra passando tra `AC_TIME_0_L` e `_R` | ☐ |
| 13 | Uscita/ritorno ai box | funziona o manca in modo documentato (assenza di `pit_lane.ai`) | ☐ |
| 14 | CSP **disattivato** | tutti i punti precedenti | ☐ |
| 15 | CSP **attivato** (annotare la versione) | tutti i punti precedenti | ☐ |
| 16 | Hotlap da `AC_HOTLAP_START_0` | avvio corretto | ☐ |

Registrare l'esito in `docs/test-reports/YYYY-MM-DD-<descrizione>.md`, con versione di AC, CSP e CM,
estratto del log e screenshot (senza contenuti Kunos riconoscibili oltre l'auto).
Se un punto fallisce: aprire una issue, aggiornare kn5-format.md o coordinate-conversion.md
e, se cambia una convenzione, scrivere un ADR.
