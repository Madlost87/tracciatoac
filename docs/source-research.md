# Ricerca sulle fonti

Data della ricognizione: **2026-12-01**. I repository sono stati clonati
(sola lettura, fuori dal repository) e letti. **Nessun file è stato copiato**
nel progetto, tranne il testo della licenza GPL-3.0 (`LICENSE`), riprodotto
testualmente come la licenza consente (sha256 `3972dc97…6986`, identico al testo FSF).

## 1. Riepilogo decisioni

| Progetto | Licenza | Commit / data | Decisione |
|---|---|---|---|
| moppius/blender-assetto-corsa-tools | GPL-3.0 (testo completo, header "or later") | `5f0c163cd75f` 2022-01-02 | **studiare**. Riuso possibile (GPL compatibile) ma non necessario |
| I-Rinka/blender-assetto-corsa-tools | GPL-3.0 (eredita) | `0c75b3d12d8b` 2026-07-07 | **studiare soltanto** |
| semiloker/assetto-corsa-gltf | MIT | `9ab1438113c0` 2026-09-20 | **studiare**. Candidato al riuso con attribuzione, se servirà |
| KinG-InFeT/blender-assetto-corsa-track-generator | Apache-2.0 | `419d3d756b29` 2026-03-03 | **studiare**. Riferimento per i file del circuito |
| gro-ove/actools (Content Manager) | Ms-PL | `e5e5c94b8dee` 2026-06-17 | **studiare**. Riferimento principale per il layout |
| RaduMC/kn5-converter | **nessuna licenza** nel repository | `79c126a07d83` 2015-12-07 | **escludere** dal riuso (consultabile solo come fonte storica) |
| leBluem/ac_tools_cmd | nessuna licenza; solo README nel repo, binari nelle release | `b4968e1af881` 2026-05-13 | **escludere** (binari non verificabili, include un ksEditor modificato) |
| ksEditorAt (ascobash, 2015) | binario derivato da strumento Kunos | — | **escludere**: non scaricato né eseguito |
| Assetto Corsa SDK locale | proprietario Kunos | — | **verifica pendente**: AC non installato su questa macchina (Linux) |
| site.hagn.io (documentazione di T. Hagnhofer) | — | — | **verifica pendente**: certificato TLS non verificabile al 2026-12-01; la verifica non è stata aggirata |
| OpenStreetMap (dati) | ODbL 1.0 | — | **usare** come sorgente della planimetria ([ADR 0011](decisions/0011-openstreetmap-source.md)) |
| Overpass API (overpass-api.de) | servizio pubblico, regole d'uso | — | **usare** solo su comando esplicito dell'utente |
| Karney (2011), "Transverse Mercator with an accuracy of a few nanometers" | articolo scientifico | — | **implementare** le serie di Krüger (formule, non codice) |
| KinG-InFeT `scripts/extract_centerline.py`, `spline_utils.py` | Apache-2.0 | `419d3d7` | **studiare** in futuro (centerline da mesh, linea AI); non usati |

## 2. Dettaglio per progetto

### 2.1 moppius/blender-assetto-corsa-tools
- URL: https://github.com/moppius/blender-assetto-corsa-tools
- Licenza: GPL-3.0 (`LICENSE.txt`); header nei file "version 3 … or (at your option) any later version". Copyright (C) 2014 Thomas Hagnhofer.
- Esaminato: `exporter/kn5_writer.py`, `node_writer.py`, `material_writer.py`, `texture_writer.py`, `exporter_utils.py`, `utils/constants.py`, `ui/*`.
- Riutilizzabile (come conoscenza): layout v5 completo per texture, materiali, dummy, mesh;
  conversione degli assi `(x, z, −y)`; matrice scritta trasposta; UV `(u, −v)`;
  suddivisione oltre 65 536 vertici; `settings.json` con wildcard per materiali e nodi;
  lista dei nomi `AC_*` riconosciuti; default `ksAmbient = ksDiffuse = 0.4`.
- Limiti: nessuna validazione specifica per i circuiti; `try/except` generico nell'operatore;
  modifica `bpy.data` durante l'export (copia delle immagini, pack/unpack); i nodi
  mesh con genitore ricevono una trasformazione `parent.matrix_world.inverted()`,
  la cui correttezza non è chiara; bounding sphere sovrastimata; supporto dichiarato fino a Blender 3.0.
- Compatibilità con Blender attuale: non verificata; usa `calc_tangents`, `loop.normal` e `to_mesh()`,
  API in parte cambiate in 4.1+ (auto-smooth rimosso).
- Decisione: studiare. Il codice è GPL-3.0 e quindi legalmente riutilizzabile
  (questo progetto è GPL-3.0-or-later), ma la sua struttura (writer accoppiato a `bpy`)
  contrasta con [ADR 0003](decisions/0003-pure-writer-separation.md).

### 2.2 I-Rinka/blender-assetto-corsa-tools
- URL: https://github.com/I-Rinka/blender-assetto-corsa-tools
- Licenza: GPL-3.0 (eredita da moppius).
- Differenze rispetto a moppius (diff completo esaminato): CLI interattiva `cli_export.py`,
  ruoli delle parti auto, rotazione dell'asse "forward" della radice, suddivisione uniforme
  delle mesh grandi, centratura dei wrapper. Il layout binario non cambia.
- Utile per i circuiti: poco (orientato alle auto). Conferma che il layout v5 di moppius è ancora in uso nel 2026.
- Decisione: studiare soltanto.

### 2.3 semiloker/assetto-corsa-gltf
- URL: https://github.com/semiloker/assetto-corsa-gltf
- Licenza: MIT, Copyright (c) 2026 semiloker.
- Esaminato: `src/acgltf/kn5.py` (reader), le note su assi, matrici e UV in `convert.py`, `README`, `docs/`.
- Riutilizzabile: reader v5/v6 e skinned compatto. Annotazioni preziose: `depthMode`
  è un int32, la v6 ha una parola in più, le mesh skinned **non** hanno bounding
  sphere né `isRenderable`, rilevamento del marker di cifratura CSP, assi
  "+X sinistra, +Z avanti, destrorso, CCW" misurati con volumi con segno.
- Limiti: è un reader. Le texture cifrate vengono rifiutate, come facciamo anche noi.
- Compatibilità: Python puro, nessuna dipendenza da Blender.
- Decisione: studiare. Abbiamo scritto un reader indipendente, così che un bug simmetrico
  tra il nostro writer e il nostro reader resti improbabile e il confronto con le fonti rimanga utile.

### 2.4 KinG-InFeT/blender-assetto-corsa-track-generator
- URL: https://github.com/KinG-InFeT/blender-assetto-corsa-track-generator (disponibile).
- Licenza: Apache-2.0.
- Esaminato: `scripts/export_kn5.py`, `setup_mod_folder.py`, `init_blend.py` (helper), README.
- Riutilizzabile (conoscenza): pipeline completa per circuiti, eseguita in Blender
  ≥ 5.0 con `blender --background`; KN5 v6 con extra=0; UV `1 − v`;
  `surfaces.ini` **senza** `KEY=WALL` ("definirlo renderebbe i muri guidabili",
  coerente con i circuiti Kunos secondo l'autore); niente `models.ini` per layout singolo;
  campi di `ui_track.json`; orientamento degli helper con +Y locale lungo il senso di marcia.
- Limiti: README e messaggi in italiano, legati alla struttura dei loro progetti; `try/except Exception: pass`
  sul calcolo delle tangenti; gli helper sono esportati come dummy con un box mesh
  visibile; materiali con un `i16` unico per blend e alpha.
- Compatibilità: dichiarata Blender 5.0+. Il nostro adapter usa le stesse API moderne (`corner_normals`).
- Decisione: studiare. Usiamo l'evidenza "funziona in gioco" dichiarata dall'autore come
  indizio, **non** come verifica.

### 2.5 gro-ove/actools (Content Manager)
- URL: https://github.com/gro-ove/actools (checkout sparso di `AcTools/Kn5File`, `AcTools/*.cs`).
- Licenza: Microsoft Public License (Ms-PL).
- Esaminato: `Kn5Writer.cs`, `Kn5Basic.cs` (reader), `Kn5Header.cs`, `Kn5Node.cs`, enum
  `Kn5MaterialBlendMode`/`DepthMode`, `ExtendedBinaryWriter.cs`, `CommonAcConsts.cs`.
- Riutilizzabile (conoscenza): la definizione più completa disponibile. Stringhe con
  lunghezza int32 (override del 7-bit di .NET), ordine `M11..M44` della matrice,
  versione scritta di default **5**, campi delle mesh skinned, `MisteryBytes`.
- Limiti: C#/.NET, non riutilizzabile direttamente in Blender. Ms-PL non è compatibile con GPL
  per il codice copiato; per questo non copiamo nulla.
- Decisione: studiare.

### 2.6 RaduMC/kn5-converter
- URL: https://github.com/RaduMC/kn5-converter. Nessun file di licenza: tutti i diritti riservati per default.
- KIN dichiara di aver ricavato il formato da qui. Non esaminato oltre la struttura dei file.
- Decisione: escludere dal riuso.

### 2.7 Strumenti da riga di comando di ksEditor
- ksEditor ufficiale (SDK su Steam, sezione Strumenti): non risulta una modalità CLI documentata.
- `ksEditorAt` (ascobash, 2015, https://ascobash.wordpress.com/2015/07/22/kseditor/):
  ksEditor modificato con `ksEditorAt.exe kn5track dest.kn5 src.fbx`. L'autore scrive di
  non aver testato quella modalità. Un commento riporta che, lanciato da batch, il `.fbx.ini` viene ignorato.
- `leBluem/ac_tools_cmd`: redistribuisce `ksEditorAT` e strumenti `kn52fbx`, `kn5FIX_by_INI`, `KN5Join`.
- Decisione: **escludere** sia come dipendenza sia come oggetto di test automatici
  ([ADR 0001](decisions/0001-native-kn5-writer.md)). Binari modificati di uno strumento
  proprietario, nessuna licenza, impossibili da verificare. Non scaricati né eseguiti.

### 2.8 Documentazione comunitaria (web)
- Guida "Build your first track" su assettocorsamods.net:
  https://assettocorsamods.net/threads/build-your-first-track-basic-guide.12/. Fonte dei nomi `1ROAD`, `AC_START_0` ecc.
- Thread "Proper key for surface.ini":
  https://assettocorsamods.net/threads/proper-key-for-surface-ini.3757/. Riporta che la chiave è
  il nome senza il numero iniziale (`1ROAD_x` → `ROAD`), che il numero deve essere > 0 e
  che ROAD/GRASS/KERB/SAND sono già definiti in `system/data/surfaces.ini` del gioco.
- Hagn's site, pagina `surfaces.ini`: https://site.hagn.io/assettocorsa/modding/tracks/data/surfaces-ini
  (contenuto letto solo tramite snippet del motore di ricerca; accesso diretto pendente per errore TLS).
- Pagine lette solo attraverso estratti dei risultati di ricerca: le informazioni
  sono classificate **P** o **H** nei documenti.

## 3. Verifiche pendenti (non inventate)

| Verifica | Motivo per cui è pendente | Come chiuderla |
|---|---|---|
| Contenuto dell'SDK di Assetto Corsa (`sdk/`, esempi, documentazione ksEditor) | AC non installato qui (Linux, nessuna libreria Steam) | su Windows con AC: elencare i file di `…/assettocorsa/sdk` e annotare versione ed esempi, senza copiarli nel repo |
| `system/data/surfaces.ini` del gioco (valori di ROAD/GRASS/KERB/SAND) | file Kunos, non disponibile | leggere localmente e confrontare con i nostri default, senza copiarlo |
| KN5 prodotto da ksEditor da un FBX nostro | serve Windows + SDK | [testing-strategy.md](testing-strategy.md) §5 |
| Orientamento degli helper | serve il gioco | checklist manuale, passo 6 |
| Documentazione di site.hagn.io | errore di certificato TLS | riprovare da un'altra rete o browser |

## 4. Fonti per le strade reali (aggiunta 2026-12-01)

- **OpenStreetMap**: formato XML OSM 0.6 e JSON Overpass, documentati su wiki.openstreetmap.org.
  Il nostro parser legge solo nodi, way e tag; le relazioni vengono ignorate.
- **Proiezione**: C. F. F. Karney, *Transverse Mercator with an accuracy of a few nanometers*,
  J. Geodesy 85 (2011). Coefficienti α/β al 6° ordine in n. Verifica con valori noti:
  arco di meridiano a 45° = 4 984 944,378 m (WGS84).
- **Catmull-Rom centripeta**: Yuksel, Schaefer, Keyser, *Parameterization and applications of
  Catmull-Rom curves* (2011). Garantisce assenza di cuspidi e auto-intersezioni nei segmenti.
- **DTM italiani** (prossimo passo, non ancora usati): TINITALY 10 m (INGV, CC BY 4.0); DTM LiDAR
  regionali 1–2 m (licenze per regione, da verificare caso per caso); Copernicus GLO-30 (30 m, solo sfondo).
