# Mizzole – Castagnè via Bisano · tracciato per Assetto Corsa

![Via della Torre a 6,4 km: bosco, guardrail, delineatore di curva](docs/manuale/img/anteprima-via-della-torre.jpg)

Una strada vera delle colline a est di Verona, da Mizzole a Castagnè passando per la SP35,
Via Bisano e Via della Torre (circa **7,4 km**, da punto a punto), ricostruita per
**Assetto Corsa** su PC con dati aperti (OpenStreetMap, DTM LiDAR della Regione del Veneto),
texture originali o CC0 e un rilievo visivo su Street View ogni 50 m. Il tracciato si
gioca anche in VR con Custom Shaders Patch.

Il repository contiene **tre cose**:

1. **il tracciato pronto da installare** (`release/`);
2. **il progetto Blender** da cui è esportato (`release/blender/`);
3. **lo strumento che li produce**: `ac_track_exporter`, un esportatore Blender → KN5 in
   Python puro, con la pipeline che costruisce strada, terreno e scenografia da dati
   reali, più la documentazione completa per rifare tutto o costruire un altro tracciato.

## Scarica e gioca

1. Scarica [`release/actx_mizzole_castagne.zip`](release/actx_mizzole_castagne.zip)
   (~67 MB; su GitHub: pulsante *Download raw file*).
2. Trascinalo sulla finestra di **Content Manager**, oppure estrai la cartella
   `actx_mizzole_castagne` in `<cartella di Assetto Corsa>\content\tracks\`.
3. In gioco cerca **"Mizzole - Castagne via Bisano"** (modalità Pratica).

Dettagli, requisiti, verifica SHA-256 e problemi noti: [release/LEGGIMI.md](release/LEGGIMI.md).

## Cosa c'è nel repository

| Percorso | Contenuto |
|---|---|
| `release/` | tracciato pronto (`.zip`), progetto Blender (`blender/*.blend.zip`), impronte SHA-256 |
| `src/ac_track_exporter/` | il pacchetto Python: writer KN5, geodati, scenografia (adapter Blender), pacchetto e installazione |
| `scripts/` | build del tracciato, generazione delle texture, rendering di controllo, rilascio |
| `assets/` | texture e atlanti usati dalla build, file di rilievo Street View (`mizzole-*-streetview.json`), configurazione CSP |
| `track-sources/` | dati di ingresso della strada (percorso OSM, DTM, contesto) quando la licenza ne permette la pubblicazione |
| `docs/manuale/` | **il manuale completo** (vedi sotto) |
| `docs/` | specifiche tecniche (formato KN5, coordinate, validazione), decisioni (ADR), rapporti di prova |
| `tests/` | test unitari, di integrazione, golden KN5 e test dentro Blender |

## Manuale

| Capitolo | Di cosa parla |
|---|---|
| [Panoramica](docs/manuale/01-panoramica.md) | cos'è, numeri, stato, chi ha fatto cosa |
| [Storia e metodo](docs/manuale/02-storia-e-metodo.md) | cronologia, rilievo Street View, prove in VR, bug importanti |
| [Architettura](docs/manuale/03-architettura.md) | moduli, flusso dei dati, ordine della build |
| [Dati e fonti](docs/manuale/04-dati-e-fonti.md) | da dove viene ogni dato, licenze, attribuzioni |
| [Costruire il tracciato](docs/manuale/05-costruire-il-tracciato.md) | da un PC pulito al tracciato installato |
| [Replicare un altro tracciato](docs/manuale/06-replicare-un-altro-tracciato.md) | guida passo passo per un'altra strada |
| [Scenografia](docs/manuale/07-scenografia.md) | terreno, superfici, vegetazione, recinzioni, arredo, segnaletica, collisioni |
| [Progetto Blender](docs/manuale/08-progetto-blender.md) | cosa contiene il `.blend`, come aprirlo, modificarlo e riesportarlo |
| [Formato KN5 e pacchetto AC](docs/manuale/09-formato-kn5-e-pacchetto-ac.md) | come nasce il KN5, cartella del tracciato, CSP, installazione |
| [Verifica e qualità](docs/manuale/10-verifica-e-qualita.md) | test, viste dal KN5, controlli in gioco, limiti |
| [File di rilievo](docs/manuale/11-file-di-rilievo.md) | formato dei JSON di guardrail, recinzioni, arredo e segnaletica |

## Costruire da zero (in breve)

Serve Windows, Python 3.10+ e Blender 4.5 LTS (portable va benissimo).

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
blender --background --factory-startup --python-exit-code 2 --python scripts\build_real_road.py -- --project <file progetto>.json
```

La procedura completa, con i dati di ingresso e la verifica, è in
[Costruire il tracciato](docs/manuale/05-costruire-il-tracciato.md).

## Licenze e attribuzioni

- Codice: **GPL-3.0-or-later** ([LICENSE](LICENSE)).
- Dati e texture: vedi [ATTRIBUZIONI.md](ATTRIBUZIONI.md). In breve: strada e contesto
  © OpenStreetMap contributors (ODbL 1.0); quote del terreno Regione del Veneto; modelli e
  foto di partenza di vegetazione e asfalto Poly Haven (CC0). Street View è servito solo
  come riferimento visivo: nessuna immagine Google è inclusa.
- "Assetto Corsa" è un marchio dei rispettivi titolari. Progetto non affiliato a Kunos
  Simulazioni.
