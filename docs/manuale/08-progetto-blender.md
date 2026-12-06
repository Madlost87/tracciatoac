# 8. Il progetto Blender

Questo capitolo descrive il file `actx_mizzole_castagne.blend`: dove trovarlo, come aprirlo,
che cosa contiene oggetto per oggetto e che cosa conviene (o non conviene) farci a mano.
Tutti i numeri sono stati letti il 5 dicembre 2026 dal `.blend` della build corrente con uno
script di ispezione in sola lettura (Blender 4.5.9 LTS in background, file mai salvato).

> **In una riga.** Il `.blend` è un **risultato** della build, non la sorgente. Si apre, si
> guarda, si può ritoccare per provare un'idea; ma le modifiche permanenti vanno fatte nel
> codice o nei file JSON e poi si ricostruisce tutto con
> [build_real_road.py](../../scripts/build_real_road.py) (vedi
> [05-costruire-il-tracciato.md](05-costruire-il-tracciato.md)).

## 8.1 Dove si trova e come si apre

### Dalla release

Il progetto è pubblicato nel repository GitHub `Madlost87/tracciatoac`
(<https://github.com/Madlost87/tracciatoac>) come
[`release/blender/actx_mizzole_castagne.blend.zip`](../../release/blender/actx_mizzole_castagne.blend.zip) (circa 57 MB, secondo
[release/LEGGIMI.md](../../release/LEGGIMI.md)). Lo zip è prodotto da
[make_release.py](../../scripts/make_release.py) e contiene, in radice, due soli file:

| File | Contenuto |
|---|---|
| `actx_mizzole_castagne.blend` | la scena completa, con tutte le texture incorporate (*packed*) |
| `mizzole_castagne.centerline.json` | la linea centrale della strada (un punto ogni ~2 m), usata dagli script di controllo |

Estraili **nella stessa cartella**: gli script di rendering cercano il JSON accanto al `.blend`.
L'impronta dello zip si controlla con `SHA256SUMS.txt`, come per il tracciato:

```powershell
Get-FileHash .\blender\actx_mizzole_castagne.blend.zip -Algorithm SHA256
```

Nota: nella copia locale del repository usata per scrivere questo capitolo la cartella
`release/` conteneva solo `LEGGIMI.md`; gli zip si generano con `make_release.py` (comando in
testa allo script). Che lo zip pubblicato su GitHub corrisponda alla build descritta qui è
*da verificare* con `SHA256SUMS.txt`.

### Dalla build locale

Chi costruisce il tracciato da sé trova lo stesso file in
`build/mizzole-castagne/campione/actx_mizzole_castagne.blend` (circa 84 MB), con accanto
`mizzole_castagne.centerline.json` e la cartella del pacchetto `actx_mizzole_castagne/`.
La cartella `build/` è esclusa da git (vedi `.gitignore`).

### Quale Blender

Il file è salvato da **Blender 4.5.9 LTS** (versione del file 4.5). Scarica Blender 4.5 LTS
dal sito ufficiale: <https://www.blender.org/download/lts/4-5/> (archivio di tutte le
versioni: <https://download.blender.org/release/Blender4.5/>). La versione *portable* in zip
va benissimo ed è quella usata nel progetto. Versioni più recenti dovrebbero aprirlo;
versioni precedenti alla 4.2 no (*da verificare* caso per caso).

Il file è autosufficiente: nessuna libreria collegata e tutte le immagini usate (62) sono
incorporate. La copia pubblicata in `release/blender/` è passata da
[clean_blend_for_release.py](../../scripts/clean_blend_for_release.py), che toglie i percorsi
locali (cartelle temporanee, cartella dell'utente) e i dati orfani: per questo ha 62 immagini
invece delle 64 della build locale. Si apre con doppio clic o da *File → Open*.

Consigli alla prima apertura:

- la strada misura ~7,4 km e la scenografia arriva a ~11 km: alza *View → Clip End* della
  vista 3D (per esempio a 20 000 m), altrimenti il paesaggio lontano viene tagliato;
- la scena ha ~472 000 triangoli: la modalità *Solid* è fluida, *Material Preview* è più lenta
  ma mostra le texture e la trasparenza delle sagome;
- l'origine (0, 0, 0) **non** è la partenza: la partenza è intorno a X −1817, Y −978 (vedi
  §8.4). Selezionando `AC_START_0` e premendo `.` del tastierino (*View Selected*) ci si arriva.

## 8.2 Che cosa contiene: i numeri

| Voce | Valore |
|---|---|
| Oggetti nella scena | 211: 205 mesh + 6 empty `AC_*` |
| Oggetti nel file | 212 (uno orfano, vedi §8.6) |
| Mesh | 206 |
| Materiali | 68 (67 usati + 1 orfano) |
| Immagini | 64, **tutte incorporate**, ~49,9 MB di PNG; 62 usate |
| Collezioni | nessuna: tutto è nella *Scene Collection* |
| Camere, luci, mondo | nessuno |
| Unità | `METRIC`, `scale_length` 1,0, metri: 1 unità Blender = 1 m |
| Motore di rendering | EEVEE (`BLENDER_EEVEE_NEXT`) |
| Modificatori, genitori | nessuno: geometria già "applicata", gerarchia piatta |
| Oggetti nascosti | nessuno |
| UV | una mappa `UVMap` per mesh |
| Proprietà personalizzate | nessuna su scena, oggetti, mesh e materiali |
| Triangoli totali | **472 140**, gli stessi del KN5 |

Le due immagini non usate sono `leaves.png` e `wall.png` (zero utenti): restano nel file, ma
l'esportatore non le scrive nel KN5, che infatti contiene 62 texture.

Anche le impostazioni del pannello *AC Track* (`Scene.ac_track`) **non** sono salvate nel
file: la build gira con `--factory-startup`, senza add-on, e il blocco che le compila in
[build_real_road.py](../../scripts/build_real_road.py) viene saltato. Aprendo il file con
l'add-on attivo, il pannello mostra quindi i valori predefiniti (`my_track`, `//ac_export`):
vanno compilati a mano o tramite un `ac_track.json` (§8.7).

## 8.3 Le famiglie di oggetti e come le legge Assetto Corsa

AC non ha "livelli": tutto ciò che conta è il **nome** di ogni oggetto, che diventa il nome
del nodo nel KN5. Le regole, implementate in
[blender_adapter.py](../../src/ac_track_exporter/addon/blender_adapter.py) e
[surfaces.py](../../src/ac_track_exporter/track/surfaces.py), sono tre:

1. **`<numero><CHIAVE>_<qualcosa>`** (per esempio `1ROAD_main`): mesh *fisica*. La chiave è
   il testo fra il numero e il primo `_`; deve avere una definizione in `data/surfaces.ini`
   (grip, suono, vibrazioni). Il numero serve solo a distinguere le mesh e deve essere ≥ 1.
   `WALL` è speciale: collisione solida, non compare in `surfaces.ini`.
2. **`AC_*`**: *helper* (empty in Blender, nodo dummy nel KN5) che il gioco usa per spawn e
   cronometraggio.
3. **Qualsiasi altro nome** (qui `SCENERY_*` e `CONTEXT_*`): mesh solo visiva, senza fisica.
   Le ruote non la "vedono": un muro che non ha anche una `1WALL` si attraversa.

Dettagli sul formato: [09-formato-kn5-e-pacchetto-ac.md](09-formato-kn5-e-pacchetto-ac.md).

| Famiglia | Oggetti | Triangoli | Cos'è | Superficie in `surfaces.ini` |
|---|---:|---:|---|---|
| `1ROAD` | 1 | 32 800 | `1ROAD_main`, la carreggiata: griglia di 4 quad per sezione, sezioni ogni 2 m e più fitte (fino a 8 ogni 2 m) nei tornanti; 5 materiali di asfalto per zona | `ROAD` 0,98 |
| `1VERGE` | 1 | 7 400 | `1VERGE_L`, banchina sinistra di 0,6 m | `VERGE` 0,88 |
| `2VERGE` | 1 | 7 400 | `2VERGE_R`, banchina destra | `VERGE` 0,88 |
| `3GRASS` | 1 | 121 644 | `3GRASS_terrain`, il terreno da DTM con 8 materiali (prati, sfondi) | `GRASS` 0,74 |
| `1WALL` | 1 | 19 084 | `1WALL_proxy`, pareti e paletti di collisione invisibili | (collisione) |
| `CONTEXT` | 22 | 41 773 | edifici, tetti, muri, chiesa e vigneti da OpenStreetMap | nessuna |
| `SCENERY` | 178 | 267 439 | tutta la scenografia (tabella sotto) | nessuna |
| `AC` | 6 (7 dalla prossima build, con `AC_HOTLAP_START_0`) | 0 | helper di spawn e cronometraggio (§8.4) | — |
| **Totale** | **211** | **472 140** | | |

I valori di grip vengono da [ADR 0015](../decisions/0015-grip-and-collisions.md) e sono
scritti dalla build, non dal `.blend` (vedi §8.7).

`CONTEXT_vines` (vigneti, 31 768 triangoli) supera da solo i 65 536 vertici di un nodo KN5 e
viene diviso automaticamente in due nodi all'esportazione (avviso `GEO_SPLIT`); lo stesso
succede ai tre `SCENERY_valley_woodland_*`. I restanti 21 oggetti `CONTEXT_*` sono volumi
edilizi a colori (`CONTEXT_avorio`, `CONTEXT_ocra`, …), facciate, tetti, muri e la chiesa:
10 005 triangoli in tutto.

### Dentro `SCENERY_*`

| Gruppo (prefisso) | Oggetti | Triangoli | Origine nel codice |
|---|---:|---:|---|
| `SCENERY_valley_woodland_0..2` (boschi di sfondo) | 3 | 106 080 | `backdrop_adapter.py` |
| `SCENERY_impostor_*`, `billboard_trees_*`, `low_undergrowth`, `cypress` (vegetazione) | 13 | 67 772 | `vegetation_adapter.py`, `scenery_adapter.py` |
| `SCENERY_surveyed_guardrail_1..16` | 16 | 50 008 | `roadside_adapter.place_guardrails` |
| `SCENERY_road_markings`, `asphalt_repairs` (segnaletica, rappezzi) | 2 | 13 906 | `track/road_markings.py`, `surface_adapter.py` |
| `SCENERY_sample_*` (tratto campione 40–520 m) | 12 | 8 740 | `sample_section.py` |
| `SCENERY_posts`, `SCENERY_bands` (paletti delineatori bianchi con fascia nera) | 2 | 6 984 | `scenery_adapter.py` |
| `SCENERY_fence_*` (recinzioni) | 6 | 4 854 | `fence_adapter.py` |
| `SCENERY_props_*`, `pole*`, `wire`, `curve_chevrons`, `rubber`, `tractor_red` (arredo) | 9 | 2 360 | `furniture_adapter.py` e altri |
| `SCENERY_horizon` (anelli di chiusura dell'orizzonte) | 1 | 2 109 | `horizon_adapter.py` |
| `SCENERY_START_*`, `SCENERY_FINISH_*` (portali, scacchi, scritte, transenne, semaforo) | 77 | 1 997 | `event_adapter.py` |
| `SCENERY_drystone_wall_1..5` (muri a secco) | 5 | 1 672 | `roadside_adapter.drystone_walls` |
| `SCENERY_Mizzole_*` (bar e cortile a Mizzole, vicino alla partenza) | 32 | 957 | `event_adapter.py` |

Tutti i file citati sono in [`src/ac_track_exporter/addon/`](../../src/ac_track_exporter/addon/)
o [`src/ac_track_exporter/track/`](../../src/ac_track_exporter/track/). Che cosa rappresenta
ogni elemento e da quale rilievo viene è spiegato in [07-scenografia.md](07-scenografia.md) e
in [11-file-di-rilievo.md](11-file-di-rilievo.md).

## 8.4 Gli helper `AC_*`

Sono empty (frecce in Blender) senza scala né figli. Le coordinate sono nel sistema locale del
progetto: X verso est, Y verso nord, Z in metri sopra la quota del primo punto della strada.

| Helper | Posizione X, Y, Z (m) | Rotazione Z | Significato |
|---|---|---:|---|
| `AC_PIT_0` | −1818,83, −978,31, −0,08 | 73,46° | piazzola box: dove compare l'auto in Pratica/Hotlap. ~31 m dall'inizio, mezzo metro di lato |
| `AC_START_0` | −1816,78, −978,29, −0,25 | 78,14° | posizione 0 della griglia di partenza, ~34 m dall'inizio |
| `AC_HOTLAP_START_0` | come `AC_START_0` | 78,14° | partenza dell'Hotlap, dietro la via |
| `AC_AB_START_L` | −1789,94, −978,55, −1,45 | −107,71° | via del cronometraggio da A a B, lato sinistro, a ~60 m |
| `AC_AB_START_R` | −1792,60, −986,89, −1,45 | −107,71° | idem, lato destro |
| `AC_AB_FINISH_L` | 1751,45, 712,25, 353,70 | −112,84° | arrivo, sinistra, ~100 m prima della fine della strada |
| `AC_AB_FINISH_R` | 1748,06, 704,19, 353,70 | −112,84° | idem, destra |

Il `.blend` del rilascio attuale è precedente al cambio di nomi: lì le porte si chiamano
ancora `AC_TIME_0_L/R` e `AC_TIME_1_L/R` e `AC_HOTLAP_START_0` manca. Le posizioni sono le
stesse.

Come li calcola la build ([build_real_road.py](../../scripts/build_real_road.py)):

- gli helper sono 0,4 m sopra la linea centrale; le porte `AC_AB_*` stanno 1 m fuori dal
  bordo della carreggiata, una per lato;
- `AC_START_0`, `AC_HOTLAP_START_0` e `AC_PIT_0` sono ruotati di 180° in più rispetto alle porte: nel KN5 il davanti
  dell'auto è il +Z locale dell'helper, che in Blender corrisponde al **−Y locale** dell'empty.
  Per questo le frecce di spawn e quelle delle porte, in Blender, puntano in versi opposti.
  (Il documento [coordinate-conversion.md](../coordinate-conversion.md) descrive ancora la
  convenzione "+Y avanti" come ipotesi: per spawn e box fa fede il codice.)
- i ~100 m dopo `AC_AB_FINISH` servono per rallentare dopo il traguardo
  ([ADR 0014](../decisions/0014-real-road-joins-and-event.md)).

C'è una sola piazzola (`pitboxes: 1`). Il cronometraggio da A a B segue la convenzione dei
mod di cronoscalata ([cap. 9](09-formato-kn5-e-pacchetto-ac.md) §9.8).

## 8.5 Materiali e texture

In Blender ogni materiale è un *Principled BSDF* con un nodo *Image Texture* collegato a
*Base Color*. Lo **shader di AC non è scritto nel `.blend`**: lo decide l'esportazione.

| Gruppo | Materiali | In Blender | Nel KN5 della build |
|---|---|---|---|
| Opachi | 50 (asfalti, prati, facciate, pali, guardrail, segnaletica…) | Alpha non collegato | `ksPerPixel`, blend opaco |
| Ritagli (*cutout*) | 17: `mat_vine`, `mat_tree_cutout_0..2`, `mat_cutout_*` (alberi, ulivi, cespugli, erba di banchina, 4 recinzioni, `mat_cutout_invisible`) | uscita *Alpha* dell'immagine collegata ad *Alpha* del BSDF | `ksPerPixelAT`, alpha test, *alpha to coverage*, `ksAlphaRef` 0,3 per le recinzioni e 0,45 per gli altri |
| Orfano | `Acciaio zincato` | senza nodi | non esportato (§8.6) |

Tutti i materiali hanno in Blender *Blend Mode* `HASHED` / *Render Method* `DITHERED` (il
predefinito di Blender 4.5); in *Material Preview* le sagome appaiono quindi trasparenti.

`mat_cutout_invisible` usa `invisible.png` (4×4 px, alpha 0) ed è il materiale di
`1WALL_proxy`: in gioco il nodo è anche marcato non renderizzabile, così le pareti di
collisione non si vedono ([changelog](../../CHANGELOG.md), voce "Sagome scure").

Alcune immagini (`meadow_large.png`, `drystone_wall.png`, le recinzioni, gli impostor della
vegetazione) conservano un percorso relativo `//..\..\..\assets\...` che punta alla cartella
`assets/` del repository: è solo un'indicazione di provenienza, perché i dati usati sono quelli
incorporati. Le più pesanti sono `grass_dry_meadow.png`, `grass_uplands_meadow.png` e
`meadow_large.png` (2048×2048, ~8,5 MB ciascuna).

## 8.6 La libreria `moduli-bordo-strada.blend`

Nella cartella dei dati di ingresso della strada (`track-sources/mizzole-castagne/`, quella
indicata da `source_dir` nel file di progetto; una copia è anche in `build/mizzole-castagne/`)
c'è un piccolo `.blend` di 407 KB con i profili dei moduli di bordo strada:

| Oggetto | Triangoli | Materiale |
|---|---:|---|
| `Guardrail singolo a doppia onda` | 76 | `Acciaio zincato` |
| `Guardrail doppio a onde` | 128 | `Acciaio zincato` |
| `Staccionata a due traverse` | 48 | `Legno stagionato` |
| `Staccionata a stecche verticali` | 156 | `Legno stagionato` |

Niente immagini, materiali senza nodi, unità metriche. **La build lo usa**:
`place_guardrails` in
[roadside_adapter.py](../../src/ac_track_exporter/addon/roadside_adapter.py) apre il file con
`bpy.data.libraries.load(..., link=False)` e importa solo i profili nominati nei rilievi
(`guardrails.json` nella cartella dei dati e
[assets/mizzole-guardrails-streetview.json](../../assets/mizzole-guardrails-streetview.json)).
Oggi tutti i 16 tratti usano `Guardrail singolo a doppia onda`: il profilo, lungo 2 m, viene
ripetuto lungo il bordo, ogni vertice viene appoggiato sul terreno con un raggio verticale e il
materiale viene sostituito da `mat_guardrail_steel`. Le due staccionate e il guardrail doppio
non sono usati dalla build attuale (le recinzioni vengono da `fence_adapter.py`).

L'import lascia nel `.blend` finale l'oggetto `Guardrail singolo a doppia onda`, fuori dalla
scena e con *fake user*, e il suo materiale `Acciaio zincato`: sono l'oggetto e il materiale
"in più" del §8.2. Non vengono esportati. Se il file della libreria manca, la build si ferma
con un errore. Che la libreria sia pubblicata nel repository è *da verificare*: nella copia
locale non c'è una cartella `track-sources/` dentro il repository.

## 8.7 Il `.blend` e la build: chi comanda

Il `.blend` è salvato da [build_real_road.py](../../scripts/build_real_road.py) **dopo** aver
scritto il pacchetto. In mezzo, la build fa sul documento KN5 alcune cose che il `.blend` non
ricorda:

1. trasforma i 17 materiali di ritaglio in `ksPerPixelAT` con alpha test e *alpha to coverage*;
2. marca `1WALL_proxy` come non renderizzabile e senza ombre (`hide_proxies`);
3. definisce le superfici `GRASS` e `VERGE` (grip 0,74 e 0,88);
4. scrive `extension/ext_config.ini` per CSP (GrassFX, RainFX, luci) e lo aggiunge al manifest.

Per questo **riesportare il `.blend` con l'add-on non ridà il KN5 pubblicato**. L'ho
verificato sul file della build:

- senza configurazione la validazione si ferma con 4 errori `SURF_UNKNOWN_KEY` (manca la
  definizione di `VERGE`);
- con un `ac_track.json` che definisce `GRASS` e `VERGE` e mette `ksPerPixelAT` sui 17 ritagli,
  l'esportazione riesce (0 errori, 4 avvisi `GEO_SPLIT`) e il KN5 ha gli stessi nodi (228), mesh
  (221), vertici (1 040 521) e triangoli (472 140) e la stessa dimensione (98 195 004 byte), **ma
  non è identico**: i 17 ritagli restano senza flag di alpha test e con blend opaco,
  `1WALL_proxy` resta renderizzabile, manca `extension/ext_config.ini` e `ui/ui_track.json`
  perde paese, città e descrizione impostati dalla build. `surfaces.ini`, `map.png` e le
  immagini di `ui/` risultano invece identici byte per byte.

Regola pratica:

| Vuoi… | Fai così |
|---|---|
| spostare un guardrail, una recinzione, un cartello | modifica il JSON di rilievo in `assets/` ([11-file-di-rilievo.md](11-file-di-rilievo.md)) e ricostruisci |
| cambiare grip, materiali, CSP, posizioni di spawn | modifica il codice o i JSON e ricostruisci ([05-costruire-il-tracciato.md](05-costruire-il-tracciato.md)) |
| provare al volo un'idea | ritocca il `.blend`, esporta in una cartella di prova (§8.8), guarda il risultato; poi riporta la modifica nel codice |

Ogni ricostruzione **sovrascrive** il `.blend` (Blender tiene solo la copia `.blend1`): le
modifiche fatte a mano vanno perse. Se lavori a mano, salva con *File → Save As* con un altro
nome.

Cose da non fare se poi vuoi esportare:

- **non nascondere** oggetti che devono finire nel KN5: l'esportatore salta tutto ciò che non è
  visibile (`visible_get()`); nascondere `1WALL_proxy` per vedere meglio toglie le collisioni.
  Il prefisso `__` (due trattini bassi) esclude invece un oggetto di proposito;
- non rinominare le mesh fisiche e non cambiare le chiavi (`ROAD`, `VERGE`, `GRASS`, `WALL`);
- lascia gli `AC_*` come empty, a scala 1, senza figli;
- non cambiare unità né `scale_length`; usa immagini PNG o DDS incorporate o salvate su disco.

## 8.8 Esportare a mano: add-on e script

### Script headless

[blender_export.py](../../scripts/blender_export.py) esporta la scena aperta senza interfaccia.
Va lanciato da una copia del repository, perché importa il pacchetto da `src/`:

```powershell
$blender = "<cartella di Blender 4.5>\blender.exe"
# solo controllo (codice di uscita 0 = nessun errore, 1 = errori)
& $blender --background mio.blend --python-exit-code 2 --python scripts\blender_export.py -- --validate-only --config ac_track.json
# esportazione in una cartella di prova (mai direttamente in content\tracks)
& $blender --background mio.blend --python-exit-code 2 --python scripts\blender_export.py -- --config ac_track.json --out prova --replace
```

Al posto di `--config` si possono dare `--slug` e `--name`. `--replace` ricostruisce solo una
cartella prodotta in precedenza da questo strumento: una cartella "estranea" non viene mai
toccata. Un `ac_track.json` minimo per questo progetto (schema in
[ADR 0010](../decisions/0010-configuration.md) e
[config.py](../../src/ac_track_exporter/core/config.py), chiavi sconosciute rifiutate):

```json
{
  "schema_version": 1,
  "track": {"slug": "actx_mizzole_castagne", "name": "Mizzole - Castagne via Bisano", "pitboxes": 1},
  "surfaces": {
    "GRASS": {"friction": 0.74, "damping": 0.0, "wav": "grass.wav", "ff_effect": "GRASS",
              "dirt_additive": 0.4, "is_valid_track": false, "vibration_gain": 0.25, "vibration_length": 0.5},
    "VERGE": {"friction": 0.88, "damping": 0.0, "wav": "grass.wav", "ff_effect": "GRASS",
              "dirt_additive": 0.15, "is_valid_track": true, "vibration_gain": 0.12, "vibration_length": 0.4}
  },
  "materials": {
    "mat_vine": {"shader": "ksPerPixelAT", "properties": {"ksAlphaRef": 0.45}}
  }
}
```

(nella prova del §8.7 la voce `materials` elencava tutti i 17 ritagli). Ricorda i limiti già
detti: niente alpha test sui ritagli, proxy di collisione visibile, niente `ext_config.ini`.
Come nella build, `ui/preview.png` è un segnaposto finché `make_release.py --preview` non lo
sostituisce con un render.

### Add-on e pannello laterale

L'add-on è un'estensione di Blender 4.2+ descritta da
[blender_manifest.toml](../../src/ac_track_exporter/blender_manifest.toml) (id
`ac_track_exporter`, versione 0.1.0, licenza GPL-3.0-or-later). Si costruisce dalla cartella
`src/ac_track_exporter` con il comando usato anche da `windows.ps1 Addon`:

```powershell
& $blender --command extension build --source-dir src\ac_track_exporter --output-dir dist
```

Poi, in Blender: *Edit → Preferences → Get Extensions*, menu a discesa in alto a destra,
*Install from Disk…*, scegli `dist\ac_track_exporter-0.1.0.zip`. In alternativa
`& $blender --command extension install-file -r user_default -e dist\ac_track_exporter-0.1.0.zip`
(sintassi *da verificare* sulla propria versione).

> **Attenzione: ricostruisci l'estensione prima di installarla.** Il file
> `dist/ac_track_exporter-0.1.0.zip` presente nella copia di lavoro e l'estensione installata
> nel profilo Blender del progetto risalgono all'1–3 dicembre 2026, **prima** della correzione
> delle UV del 5 dicembre: esportano UV sbagliate (il bug dei "buchi blu", vedi
> [10-verifica-e-qualita.md](10-verifica-e-qualita.md)). Poiché la versione è sempre 0.1.0,
> disinstalla quella vecchia prima di installare la nuova. Lo script `blender_export.py` non ha
> questo problema: usa sempre il codice di `src/`.

Il pannello si trova nella vista 3D, barra laterale (`N`), scheda **AC Track**
([panels.py](../../src/ac_track_exporter/addon/panels.py)). Campi
([properties.py](../../src/ac_track_exporter/addon/properties.py)):

| Campo | Uso |
|---|---|
| *Config JSON* | `ac_track.json` facoltativo; se presente prevale sui cinque campi seguenti |
| *Slug*, *Name*, *Author*, *Description*, *Pit boxes* | metadati del tracciato |
| *Output folder* | dove costruire la cartella del tracciato (predefinito `//ac_export`, accanto al `.blend`) |
| *Replace previous build* | ricostruisce l'output se è stato prodotto dall'add-on |
| *AC content/tracks* | la cartella `content\tracks` del gioco; **viene salvata nel `.blend`** |
| *Backup folder* | dove spostare l'installazione precedente (predefinito `//ac_backups`, fuori da `tracks`) |

Pulsanti ([operators.py](../../src/ac_track_exporter/addon/operators.py)):

- **Validate Track**: raccoglie la scena e mostra errori, avvisi e suggerimenti (codici in
  [10-verifica-e-qualita.md](10-verifica-e-qualita.md)); in fondo al pannello compare "Last
  check: N errors, M warnings";
- **Export KN5**: valida e, se non ci sono errori, scrive KN5, `data/`, `ui/` e manifest
  nell'*Output folder*; con errori non scrive nulla;
- **Install/Test in Assetto Corsa**: apre una finestra con *Dry run* (attivo di default: mostra
  solo il piano) e *Replace my previous install (with backup)*. Copia `<Output folder>\<slug>`
  in `content\tracks`, rifiuta cartelle non create dallo strumento e salva la versione
  precedente nella cartella di backup.

La scritta "Experimental: not verified in-game yet" in cima al pannello è rimasta dalla prima
versione: il tracciato nel frattempo è stato provato in gioco dall'autore.

## 8.9 Rifare le viste di controllo dal KN5

[render_kn5_views.py](../../scripts/render_kn5_views.py) **non** renderizza la scena Blender:
rilegge il KN5 con il lettore del progetto, ricostruisce ogni mesh renderizzabile con le sue
UV e le texture incorporate e la renderizza con EEVEE. Vedi ciò che riceve il gioco. È lo
strumento che ha trovato il bug delle UV (tangenti scritte al posto delle UV) il 5 dicembre
2026. Le mesh del `.blend` vengono nascoste: del file servono solo il percorso e il JSON della
linea centrale accanto (oppure `--centerline <file>`).

```powershell
& $blender --background .\actx_mizzole_castagne.blend --python-exit-code 2 `
    --python scripts\render_kn5_views.py -- `
    --kn5 .\actx_mizzole_castagne\actx_mizzole_castagne.kn5 --out .\viste `
    --sample 60 400:30 --aim 1122:0:18 4860:-5
```

| Opzione | Significato |
|---|---|
| `--sample N[:yaw]` | camera sul campione N della linea centrale (~2 m l'uno), occhio a 1,05 m, 0,35 m a sinistra del centro, rivolta lungo la strada; `yaw` in gradi, positivo a sinistra |
| `--aim S:L[:B]` | camera B m (default 22) prima della progressiva S m, puntata sul punto L m a sinistra del centro (negativo = destra) alla progressiva S, 1 m da terra |
| `--fov`, `--width`, `--height` | default 75°, 1600×900 |

Le immagini sono `view-<N>-<yaw>.png` e `aim-<S>.png`; le texture estratte finiscono in
`<out>\kn5tex\`. Le mesh `1WALL*` sono saltate e i materiali con alpha test sono resi in
dithering. Il KN5 si prende dallo zip del tracciato o dalla build. Prova fatta: due viste
800×450 sul KN5 della build in circa 10 secondi. Il `.blend` non viene salvato.

Gli altri script di controllo ([scan_sky_holes.py](../../scripts/scan_sky_holes.py),
[render_sample_section.py](../../scripts/render_sample_section.py),
[render_horizon_check.py](../../scripts/render_horizon_check.py)) lavorano invece sulla scena
Blender, cercano `mizzole_castagne.centerline.json` accanto al `.blend` e **scrivono i
risultati accanto al `.blend`**: lanciali su una copia se non vuoi riempire la cartella. Sono
descritti in [10-verifica-e-qualita.md](10-verifica-e-qualita.md).

## 8.10 Come è stato ispezionato il file

Per riprodurre i numeri di questo capitolo basta uno script che legga `bpy.data` e scriva un
JSON, senza mai chiamare `save_mainfile`:

```powershell
& $blender --background .\actx_mizzole_castagne.blend --python-exit-code 2 --python ispeziona.py -- risultato.json
```

Lo script usato raggruppa gli oggetti per prefisso (il testo prima del primo `_`), conta i
triangoli con `mesh.calc_loop_triangles()`, elenca gli empty con posizione e rotazione,
materiali (nodi, immagini, collegamento dell'alpha), immagini (incorporate o no, dimensioni),
unità e proprietà personalizzate. L'impronta SHA-256 del `.blend` è stata confrontata prima e
dopo: invariata.
