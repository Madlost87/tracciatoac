# Contribuire

## Regole fondamentali

1. **Nessun contenuto Kunos o di terzi** nel repository: niente KN5, texture, file del gioco o
   dell'SDK, neanche "solo per i test". I golden si generano con `scripts/update_golden.py`.
2. **Nessun codice copiato** senza aver verificato la licenza e senza averla registrata in
   [docs/licensing.md](docs/licensing.md). Il codice di actools (Ms-PL) e quello senza licenza non si copiano.
3. **Nessuna decifratura** di KN5 protetti e nessun aggiramento di protezioni.
4. **Nessuna dichiarazione di compatibilità** senza un test in gioco registrato in `docs/test-reports/`.
5. Ogni campo binario nuovo va documentato in [docs/kn5-format.md](docs/kn5-format.md) con fonte,
   certezza e test.
6. Le decisioni architetturali vanno in un nuovo ADR (`docs/decisions/NNNN-titolo.md`), non solo in una issue o in chat.

## Codice

- Python ≥ 3.10, type hints ovunque, dataclass per il modello.
- Solo `src/ac_track_exporter/addon/` può importare `bpy`/`bmesh`/`mathutils`.
- Nessun `except Exception` generico (ruff `BLE`): eccezioni tipizzate o `Report`.
- Nessuna dipendenza runtime esterna: il codice gira nel Python di Blender.
- Docstring dove chiariscono contratti o campi binari.
- Codice e docstring in inglese, documentazione di progetto in italiano.
- `ruff format` non è imposto: alcune matrici sono allineate a mano per leggibilità.

## Prima di una PR

```bash
python -m pytest
ruff check .
mypy
```
Se si tocca l'adapter o l'add-on, eseguire anche i check Blender (`tests/blender/run_blender_tests.py`)
e indicare la versione di Blender nella PR.

Se cambia un golden: spiegare il motivo in `CHANGELOG.md` e nella PR.

## Segnalare un test in gioco

Copiare la tabella di [testing-strategy.md](docs/testing-strategy.md) §6 in
`docs/test-reports/YYYY-MM-DD-<descrizione>.md`, compilando le versioni di AC, CSP, Content Manager
e Blender e allegando un estratto di `log.txt`.

## Percorsi personali

Non committare `.blend` o JSON con percorsi assoluti personali. Usare `*.local.json`
(ignorati da git) per i percorsi di `content/tracks`.
