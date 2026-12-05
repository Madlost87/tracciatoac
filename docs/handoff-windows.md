# Prompt di passaggio su Windows

Da incollare in Claude Code (o in un altro agente di coding) sul PC Windows, **dopo** aver copiato
lì questo repository. Il testo del prompt è tutto ciò che segue la linea.

---

Stai lavorando nel repository `ac_track_exporter`, già esistente in questa cartella. NON ricrearlo
da zero: il lavoro è stato sviluppato e testato su Linux e ora va **verificato e proseguito su Windows**,
dove sono disponibili Assetto Corsa e Content Manager.

## Contesto

Il progetto esporta circuiti da Blender al formato KN5 di Assetto Corsa (PC, non ACC), senza ksEditor.
Prima di agire leggi, in quest'ordine: `README.md`, `docs/requirements.md` (MVP e criteri di accettazione),
`docs/testing-strategy.md` (in particolare la checklist in gioco del §6), `docs/kn5-format.md`,
`docs/coordinate-conversion.md`, `docs/osm-import.md`, `docs/decisions/` e `CHANGELOG.md`.

Stato al passaggio:
- Writer KN5 v5 in Python puro, parser diagnostico, validatore, generazione della cartella del circuito,
  installazione sicura, add-on Blender (Validate / Export / Install), export headless, circuito demo
  originale (`actx_demo_ring`) e import di strade reali da OpenStreetMap (strada piatta, senza quote).
- Su Linux: 172 test superati (unit, round-trip, golden, integrazione Blender 5.2.2 headless), ruff e mypy puliti.
- **Mai verificato in Assetto Corsa.** Ipotesi da confermare in gioco: orientamento degli helper
  (+Y locale dell'empty in Blender = senso di marcia), verso delle UV (`1 − v`), winding,
  `lodOut = 0`, comportamento di `surfaces.ini`, cronometraggio dei percorsi A→B.

## Obiettivi, in ordine (non saltare passi)

### 1. Ambiente Windows
- Rileva cosa è già installato: Git, Python (`py -0p`), Blender (`blender.exe`; versioni supportate
  4.2 LTS o successive), Assetto Corsa (cartella Steam `steamapps\common\assettocorsa`, controllando
  anche le librerie Steam aggiuntive in `steamapps\libraryfolders.vdf`) e Content Manager.
- Se manca qualcosa, **proponi** il comando di installazione (es. `winget install Python.Python.3.12`,
  Blender da blender.org) e chiedi conferma prima di eseguirlo. Non scaricare binari da fonti non ufficiali.
- Crea un ambiente virtuale nella cartella del repo: `py -m venv .venv`,
  `.venv\Scripts\python -m pip install -e ".[dev]"`.

### 2. Verifica del repository su Windows
- Esegui `python -m pytest`, `ruff check .` e `mypy`. Per il test Blender imposta
  `$env:ACTX_BLENDER = "<percorso di blender.exe>"`.
- Problemi da aspettarsi e **correggere nel codice** (non aggirare), con un test che li copra:
  - codifica della console (cp1252): le stampe con `©` o con caratteri accentati possono sollevare
    `UnicodeEncodeError`. Verifica i comandi `osm-fetch`, `osm-centerline` e `road`;
  - percorsi con spazi (`C:\Program Files (x86)\…`) e maiuscole/minuscole nel controllo `content\tracks`;
  - fine riga CRLF nei file generati (`surfaces.ini`, `ui_track.json`): annota cosa produce il codice
    e se AC lo accetta;
  - `os.replace` e rinomina di cartelle mentre AC o CM tengono aperti dei file.
- **Golden**: se `test_bytes_match_golden_file` fallisce ma `test_structure_matches_golden_summary`
  passa, è probabilmente una differenza della libm (vedi `docs/testing-strategy.md` §3). Indaga prima di
  rigenerare, e non rigenerare senza spiegarlo in `CHANGELOG.md`.
- Registra versione di Windows, Python e Blender e l'esito in `docs/testing-strategy.md`.

### 3. Ricognizione locale dell'SDK (sola lettura)
- Se esiste `…\assettocorsa\sdk`, elencane il contenuto (strumenti, esempi, documentazione, versione di
  ksEditor) e aggiornalo in `docs/source-research.md` §3, chiudendo le voci "pendenti".
- Leggi `…\assettocorsa\system\data\surfaces.ini` e confronta i valori di ROAD/GRASS/KERB/SAND con i
  nostri default in `src/ac_track_exporter/track/surfaces.py`. Annota le differenze nella documentazione
  **senza copiare il file né citarne blocchi interi** (è un contenuto Kunos).
- Non copiare nel repository nessun file del gioco o dell'SDK.

### 4. Test in gioco del circuito demo (criterio di accettazione MVP)
- `ac-track-exporter demo build\`
- `ac-track-exporter install build\actx_demo_ring --tracks-dir "<AC>\content\tracks" --backup-dir ac_backups`
  (dry-run): mostra il piano all'utente.
- **Chiedi conferma esplicita** prima di ripetere il comando con `--apply`: modifica l'installazione del gioco.
- Non puoi guidare tu: accompagna l'utente nella checklist di `docs/testing-strategy.md` §6, un punto alla
  volta. Prima con CSP disattivato, poi attivato.
- Dopo la sessione leggi `%USERPROFILE%\Documents\Assetto Corsa\logs\log.txt` ed estrai le righe che
  riguardano `actx_demo_ring`, KN5, superfici ed errori.
- Scrivi il resoconto in `docs/test-reports/AAAA-MM-GG-demo-ring.md` con le versioni di AC, CSP, CM e Blender,
  l'esito di ogni punto e l'estratto del log.
- Se un'ipotesi viene smentita (es. auto girata di 180°), correggi la convenzione in un solo punto,
  aggiorna documenti e test e scrivi un nuovo ADR in `docs/decisions/`. Poi ripeti il test.
- Facoltativo: apri il KN5 nell'anteprima 3D di Content Manager e annota il risultato.

### 5. Confronto con ksEditor (solo se l'SDK è presente)
Segui `docs/testing-strategy.md` §5. Il KN5 prodotto da ksEditor **non** va committato; nel repository
finiscono solo le differenze osservate, in `docs/kn5-format.md` §8.

### 6. Solo dopo il passo 4: la strada reale
L'utente fornirà gli id delle way OSM del suo tratto di strada. Segui `docs/osm-import.md`.
`osm-fetch` invia gli id a un server esterno: eseguilo solo con l'autorizzazione dell'utente.
I file con coordinate reali restano fuori da git. Il passo successivo da progettare è il DTM
(roadmap M-GEO-2): chiedi all'utente la regione e verifica la licenza dei dati prima di usarli.

## Regole (valgono sempre)
- Nessun contenuto Kunos o di terzi nel repository; nessuna decifratura di KN5 protetti.
- Non fare commit né push se l'utente non lo chiede.
- Non modificare l'installazione di Assetto Corsa senza conferma; non sovrascrivere circuiti altrui.
- Nessun percorso personale assoluto nei file versionati (usa `*.local.json`, già in `.gitignore`).
- Nessun `try/except` generico; type hints; il writer KN5 non deve importare `bpy`.
- Non inventare esiti: ciò che non hai eseguito è "pendente".
- Prima di ogni modifica importante verifica che i test passino ancora.
- Alla fine di ogni fase riporta: cosa hai fatto, l'esito dei test, cosa resta aperto e il prossimo
  passo più piccolo verificabile.
