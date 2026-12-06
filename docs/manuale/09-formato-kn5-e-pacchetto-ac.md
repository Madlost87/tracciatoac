# 9. Formato KN5 e pacchetto AC

[← Progetto Blender](08-progetto-blender.md) · [Indice](../../README.md#manuale) · [Verifica e qualità →](10-verifica-e-qualita.md)

Questo capitolo racconta come la scena diventa un file `.kn5`, cosa c'è dentro, quali nomi
Assetto Corsa riconosce, come è fatta la cartella del tracciato e come installarla. Chiude
con l'add-on Blender e con le fonti usate per capire il formato. La specifica completa,
campo per campo e con il livello di certezza di ciascuno, è in
[docs/kn5-format.md](../kn5-format.md); qui c'è quello che serve per capire e usare il progetto.

## 9.1 Il percorso in breve

```text
scena Blender ──collect_document()──► Kn5Document ──validate──► write_kn5() ──► <slug>.kn5
                 addon/blender_adapter      core/model     validation/   kn5/writer
                                                            rules
```

1. [`collect_document()`](../../src/ac_track_exporter/addon/blender_adapter.py#L186) legge la
   scena: materiali usati, immagini, mesh triangolate, empty `AC_*`.
2. [`bake_mesh()`](../../src/ac_track_exporter/core/geometry.py#L114) converte ogni mesh in
   spazio Assetto Corsa e la divide in nodi.
3. [`export_package()`](../../src/ac_track_exporter/pipeline.py#L38) valida, scrive la
   cartella e rilegge il KN5 appena scritto per un controllo dei conteggi.

Il writer ([kn5/writer.py](../../src/ac_track_exporter/kn5/writer.py)) è Python puro: non
importa `bpy` e non usa librerie esterne (perché: [cap. 3](03-architettura.md#32-le-scelte-di-fondo)).

## 9.2 Anatomia di un file KN5

Un KN5 è un unico file binario little-endian, senza indice né tabelle di offset: si legge
dall'inizio alla fine. Le stringhe sono `int32` lunghezza in byte + UTF-8, senza terminatore
([binary.py:104-111](../../src/ac_track_exporter/kn5/binary.py#L104)).

| Sezione | Contenuto | Codice |
|---|---|---|
| Header | 6 byte `sc6969` + `int32` versione (scriviamo **5**) | [writer.py:141-142](../../src/ac_track_exporter/kn5/writer.py#L141), [constants.py:9-19](../../src/ac_track_exporter/kn5/constants.py#L9) |
| Texture | numero, poi per ognuna: `active`, nome, lunghezza, **file immagine completo** | [writer.py:69-72](../../src/ac_track_exporter/kn5/writer.py#L69) |
| Materiali | numero, poi: nome, shader, blend mode (`u8`), alpha tested (`bool`), depth mode (`i32`), proprietà (nome + 10 float), mapping texture (sampler, slot, nome texture) | [writer.py:75-92](../../src/ac_track_exporter/kn5/writer.py#L75) |
| Albero dei nodi | un nodo radice; ogni nodo è seguito subito dai figli (pre-ordine) | [writer.py:95-134](../../src/ac_track_exporter/kn5/writer.py#L95) |

I primi byte del KN5 di Mizzole:

```text
73 63 36 39 36 39 | 05 00 00 00 | 3E 00 00 00 | 01 00 00 00 | 0A 00 00 00 | avorio.png | 9A D2 00 00 | 89 50 4E 47 ...
s  c  6  9  6  9  | versione 5  | 62 texture  | active = 1  | 10 byte     | nome       | 53.914 byte | inizio del PNG
```

La versione 6 aggiunge un `int32` di significato ignoto dopo la versione: il reader la legge,
il writer non la scrive ([ADR 0002](../decisions/0002-kn5-v5-first-target.md)).

### Il KN5 di Mizzole in numeri

Letto con il reader del progetto (`inspect`) sulla build del 5 dicembre 2026:

| Voce | Valore |
|---|---|
| Dimensione | circa 98 MB |
| Texture | 62, tutte PNG, circa 49,5 MB in totale |
| Materiali | 67: 50 `ksPerPixel`, 17 `ksPerPixelAT` |
| Nodi | 228: la radice `actx_mizzole_castagne`, 6 helper `AC_*`, 221 mesh |
| Vertici / triangoli | 1.040.583 / 472.140 |

Circa metà del file sono texture, l'altra metà vertici (44 byte l'uno) e indici.

```powershell
.\.venv\Scripts\python.exe -m ac_track_exporter.cli inspect <cartella-pacchetto>\actx_mizzole_castagne.kn5
```

## 9.3 Texture

Ogni texture è il file immagine intero (PNG o DDS) copiato nel KN5, non pixel grezzi.
L'adapter prende l'immagine collegata al *Base Color* del Principled BSDF (o il primo nodo
immagine del materiale), dai dati *packed* nel `.blend` o dal file su disco, e accetta solo
PNG e DDS: altri formati danno l'errore `TEX_FORMAT`
([blender_adapter.py:50-84](../../src/ac_track_exporter/addon/blender_adapter.py#L50)).
Il nome della texture nel KN5 è il nome dell'immagine Blender, con `.png` o `.dds` aggiunto se
manca.

Il progetto non contiene un encoder DDS ([ADR 0005](../decisions/0005-textures-and-dds.md)):
nel KN5 di Mizzole ci sono solo PNG, quindi **senza mipmap precalcolate**. Il validatore lo
ricorda con un suggerimento `TEX_PNG` per ogni texture. Convertire le texture in DDS
renderebbe il file più leggero da caricare; è uno dei lavori aperti (FPS in VR da verificare,
vedi [cap. 10](10-verifica-e-qualita.md)).

## 9.4 Materiali e shader

Ogni materiale Blender usato da almeno una mesh diventa un materiale KN5 con lo stesso nome.
L'adapter parte sempre dal preset `ksPerPixel`
([presets.py:15-25](../../src/ac_track_exporter/kn5/presets.py#L15)):

| Proprietà | Valore |
|---|---|
| `ksAmbient` | 0.4 |
| `ksDiffuse` | 0.4 |
| `ksSpecular` | 0 |
| `ksSpecularEXP` | 1 |
| `ksEmissive` | (0, 0, 0) |
| `ksAlphaRef` | 0 |
| texture | `txDiffuse`, slot 0 |

Blend mode opaco, nessun alpha test, depth mode normale. È un materiale volutamente semplice:
niente normal map, niente mappe di dettaglio, niente riflessi.

La build del tracciato poi modifica nel `Kn5Document` i materiali "ritagliati" (texture con
parti trasparenti: alberi a impostor, cespugli, erba di banchina, viti, reti e ringhiere,
materiale invisibile delle collisioni), cioè `mat_vine`, `mat_tree_cutout_*` e
`mat_cutout_*` ([build_real_road.py:391-397](../../scripts/build_real_road.py#L391)):

| Campo | Valore |
|---|---|
| shader | `ksPerPixelAT` |
| blend mode | 2 = alpha-to-coverage |
| alpha tested | sì |
| `ksAlphaRef` | 0.30 per le recinzioni (`mat_cutout_fence*`), 0.45 per gli altri |

Nel KN5 di Mizzole sono 17. La texture di questi materiali ha alfa a 0 o 255 e il colore sotto
i texel trasparenti è quello del fogliame, così le mipmap generate dal gioco non creano aloni
scuri o chiari (vedi `scripts/bake_vegetation_impostors.py` e
[track/sample_textures.py](../../src/ac_track_exporter/track/sample_textures.py)).

Le regolazioni che dipendono da Custom Shaders Patch (asfalto un po' lucido, superfici che si
bagnano sotto la pioggia, erba GrassFX) non sono nel KN5 ma in `extension/ext_config.ini`
(§9.11).

## 9.5 L'albero dei nodi

La gerarchia è **piatta** ([ADR 0007](../decisions/0007-coordinate-conversion.md)):

```text
dummy actx_mizzole_castagne          radice, matrice identità
├── mesh 1ROAD_main_SUB0 … SUB3      vertici già in spazio mondo AC
├── mesh 1VERGE_L_SUB0, _SUB1
├── mesh 3GRASS_terrain_SUB0 … SUB7
├── mesh SCENERY_… / CONTEXT_…       (centinaia di oggetti decorativi)
├── mesh 1WALL_proxy                 renderable = false
├── dummy AC_PIT_0                   helper: solo una matrice
├── dummy AC_START_0, AC_HOTLAP_START_0
└── dummy AC_AB_START_L, AC_AB_START_R, AC_AB_FINISH_L, AC_AB_FINISH_R
```

Regole applicate da `collect_document()` e `bake_mesh()`:

- oggetti in ordine alfabetico; quelli nascosti o con nome che inizia per `__` sono ignorati
  ([blender_adapter.py:30-44](../../src/ac_track_exporter/addon/blender_adapter.py#L30));
- gli oggetti `AC_*` devono essere **empty** e diventano nodi dummy (errore `HELPER_IS_MESH`
  altrimenti); curve e testi non convertiti in mesh sono saltati con un avviso;
- una mesh con più materiali diventa un nodo per materiale, e un nodo con più di **65.536
  vertici** (gli indici sono `u16`) viene diviso: i nomi diventano `<nome>_SUB<n>`
  ([geometry.py:179-201](../../src/ac_track_exporter/core/geometry.py#L179)). La chiave di
  superficie non cambia, perché finisce al primo `_`;
- ogni nodo mesh ha flag `active`, `cast_shadows`, `visible`, `transparent`, `renderable`,
  `layer` 0, `lodIn`/`lodOut` 0/0 (nessun LOD) e una sfera di ingombro calcolata dal centro
  del box ([model.py:109-135](../../src/ac_track_exporter/core/model.py#L109)). Nel KN5 di
  Mizzole l'unico nodo non renderizzabile è `1WALL_proxy`
  ([collision_adapter.py:193-209](../../src/ac_track_exporter/addon/collision_adapter.py#L193)).

## 9.6 Il vertice: 44 byte

Ogni vertice di una mesh statica è fatto di 11 `float32`
([writer.py:116-124](../../src/ac_track_exporter/kn5/writer.py#L116)):

| Byte | Campo | Origine |
|---|---|---|
| 0–11 | posizione x, y, z | vertice Blender × `matrix_world`, convertito in assi AC |
| 12–23 | normale x, y, z | normale per angolo (`corner_normals`), inversa trasposta della matrice, convertita |
| 24–31 | UV u, v | mappa UV attiva, con `v → 1 − v` |
| 32–43 | tangente x, y, z | `calc_tangents()` (MikkTSpace) sulla stessa triangolazione; nessuna componente di segno |

Dopo i vertici vengono il numero di indici e gli indici `u16` (tre per triangolo), l'indice
del materiale, `layer`, `lodIn`, `lodOut`, la sfera di ingombro e `isRenderable`.

Vertici identici (posizione, normale e UV arrotondate a 6 decimali, tangente a 3) vengono
fusi ([geometry.py:25-30](../../src/ac_track_exporter/core/geometry.py#L25)). Per questo il
numero di vertici dipende anche dalle UV: dopo la correzione del bug qui sotto i vertici
fusi sono aumentati e il file è diventato più piccolo.

### Il bug delle tangenti scritte come UV (trovato il 5 dicembre 2026)

Per tutte le prove in gioco fino al 4 dicembre ogni UV del KN5 era sbagliata: al posto della
coppia `(u, v)` c'erano le prime due componenti della tangente. In VR si vedevano "buchi
azzurri" sulle colline, alberi come lastre verdi a strisce, asfalto rigato, edifici senza
finestre.

- **Causa**: in `_mesh_source()` il riferimento alla mappa UV veniva preso *prima* di
  `calc_tangents()`. Quella chiamata rialloca i dati per angolo della mesh, e le UV lette
  dopo venivano da memoria già liberata, nel frattempo riempita dalle tangenti.
- **Correzione**: le UV si copiano in una lista con `foreach_get` prima di calcolare le
  tangenti ([blender_adapter.py:133-143](../../src/ac_track_exporter/addon/blender_adapter.py#L133)).
- **Perché nessun test l'aveva visto**: i controlli lavoravano sulla scena Blender, che era
  giusta, o sul KN5 senza texture. Il bug è emerso confrontando uno screenshot F8 del gioco
  con la stessa inquadratura ricostruita **dalla geometria letta nel KN5**: 0 UV uguali su
  358.096 triangoli.
- **Difese aggiunte**: il test Blender ora controlla che le UV raccolte coincidano con quelle
  del percorso Python puro, e `scripts/render_kn5_views.py` produce viste dal posto guida a
  partire dal KN5 (non dal `.blend`).

Resoconto completo: [docs/test-reports/2026-12-04-surfaces-olives-walls.md](../test-reports/2026-12-04-surfaces-olives-walls.md),
sezione "Causa trovata (5 dicembre)". Storia della caccia al bug: [cap. 2](02-storia-e-metodo.md).

![Strisce di mezzeria a 1122 m: vista ricostruita dalla geometria del KN5](img/strisce-1122m.jpg)

*Vista ricostruita dalla geometria e dalle texture lette nel KN5 (`render_kn5_views.py`):
con le UV corrette, strisce e asfalto appaiono come nella scena Blender.*

## 9.7 Conversione delle coordinate

Blender è Z-up, Assetto Corsa è Y-up; entrambi destrorsi, in metri. Implementazione:
[core/coords.py](../../src/ac_track_exporter/core/coords.py); derivazione:
[docs/coordinate-conversion.md](../coordinate-conversion.md).

| Cosa | Blender → AC |
|---|---|
| punti, normali, tangenti | `(x, y, z) → (x, z, −y)`: rotazione di −90° attorno a X, nessuna inversione dei triangoli |
| matrici degli helper | `A = C·M·C⁻¹`, scritta trasposta (convenzione DirectX), traslazione agli indici 12–14 |
| UV | `(u, v) → (u, 1 − v)` |
| scala negativa | ordine dei vertici invertito, avviso `GEO_MIRRORED` |

In pratica l'est del rilievo resta +X, il nord diventa −Z e la quota diventa +Y. La scena è
centrata sull'origine dell'asse (proiezione locale, [ADR 0012](../decisions/0012-local-projection.md))
e la quota zero è quella del primo punto della strada, così tutte le coordinate restano di
qualche chilometro e precise in `float32`.

### Orientamento degli helper

Il documento sulle coordinate descrive ancora come ipotesi la convenzione "H-ORIENT" (in
Blender il +Y locale dell'empty punta nel senso di marcia). La build del tracciato reale la
corregge per gli helper su cui compare l'auto: `AC_START_0` e `AC_PIT_0` vengono ruotati di
180°, perché secondo il commento nel codice "KN5 vehicle helpers face local +Z", cioè il −Y
locale di Blender ([build_real_road.py:176-178](../../scripts/build_real_road.py#L176)).
Controllato sul KN5 di Mizzole: l'asse +Z locale di `AC_START_0` e `AC_PIT_0` è allineato al
senso di marcia; lo stesso vale per `AC_HOTLAP_START_0`, che ha la stessa rotazione. Per i
traguardi `AC_AB_*` è il −Z (per loro conta la posizione della coppia L/R, l'orientamento non
risulta rilevante, da verificare).

Il sottocomando `road` e il circuito demo usano ancora la convenzione originale, senza la
rotazione: con quei pacchetti l'auto potrebbe comparire girata (da verificare). Il
validatore emette comunque sempre il suggerimento `HELPER_ORIENTATION`.

## 9.8 I nomi che Assetto Corsa legge

AC decide cosa è fisico e dove compare l'auto **dai nomi dei nodi** nel KN5.

### Superfici fisiche

Una mesh il cui nome è `<cifre><CHIAVE>[_qualsiasi]`, con cifre ≥ 1, è una superficie
fisica con la chiave `CHIAVE`: `1ROAD_main` → `ROAD`
([surfaces.py:17-37](../../src/ac_track_exporter/track/surfaces.py#L17)). Il numero serve solo a
distinguere oggetti diversi con la stessa chiave. Ogni chiave usata deve essere definita in
`data/surfaces.ini`, tranne `WALL`, che è un tipo speciale di collisione e non va mai scritto
nel file ([surfaces.py:90-116](../../src/ac_track_exporter/track/surfaces.py#L90)).

| Nome nel KN5 di Mizzole | Chiave | Cosa è |
|---|---|---|
| `1ROAD_main_SUB0…3` | `ROAD` | carreggiata, attrito 0.98 |
| `1VERGE_L_SUB0/1`, `2VERGE_R_SUB0/1` | `VERGE` | banchine di 0,6 m ai due lati, attrito 0.88, valide per il giro |
| `3GRASS_terrain_SUB0…7` | `GRASS` | terreno, attrito 0.74, damping 0, fuori pista |
| `1WALL_proxy` | `WALL` | pareti e paletti invisibili di collisione (circa 19.000 triangoli) |
| `SCENERY_*`, `CONTEXT_*` | — | solo grafica: nessuna fisica, le auto ci passano attraverso |

Le banchine nascono come `1GRASS_verge_L` / `2GRASS_verge_R` e vengono rinominate alla fine
della build ([build_real_road.py:377-380](../../scripts/build_real_road.py#L377)). Il motivo
delle superfici e dei valori di attrito è in [ADR 0015](../decisions/0015-grip-and-collisions.md).
Il progetto definisce di suo anche `KERB`, `SAND` e `PIT`
([surfaces.py:63-78](../../src/ac_track_exporter/track/surfaces.py#L63)), che Mizzole non usa.

### Helper (dummy `AC_*`)

| Helper | Nel KN5 di Mizzole | Uso in AC | Controllo del validatore |
|---|---|---|---|
| `AC_START_0` | sì, a ~34 m dalla partenza | posizione di partenza in griglia | ERROR se manca |
| `AC_PIT_0` | sì, a ~31 m | piazzola dei box: l'auto compare qui in Pratica | ERROR se manca |
| `AC_AB_START_L` / `_R` | sì, a ~60 m, 1 m fuori dai due bordi | via del cronometraggio da A a B | ERROR `HELPER_AB_UNPAIRED` se manca un palo o la coppia d'arrivo |
| `AC_AB_FINISH_L` / `_R` | sì, 100 m prima della fine | arrivo del cronometraggio da A a B | |
| `AC_TIME_n_L` / `_R` | no (solo nei circuiti chiusi) | linee di cronometraggio del giro | ERROR `HELPER_TIME_MISSING` se non c'è né `AC_TIME_0` né la coppia A→B; `HELPER_TIME_UNPAIRED` se spaiato |
| `AC_HOTLAP_START_0` | sì, sulla griglia (~34 m) | partenza dell'hotlap, dietro la via | HINT `HELPER_HOTLAP_MISSING` se manca |
| `AC_OPEN_START_*`, `AC_OPEN_FINISH_*`, `AC_AUDIO_*`, `AC_CREW_*` | no | riconosciuti dal validatore, non usati | |

L'adapter mette tutti gli helper direttamente sotto la radice; il validatore controlla che
non abbiano figli, che la scala sia 1 e che la numerazione parta da 0 senza buchi
([rules.py:59-122](../../src/ac_track_exporter/validation/rules.py#L59)).
Un nome `AC_*` non riconosciuto dà un avviso (`HELPER_UNKNOWN`): secondo l'exporter di moppius
un nome sconosciuto può impedire il caricamento di altri oggetti.

Il percorso è da A a B e usa la convenzione delle cronoscalate pubblicate come mod (per
esempio Trento–Bondone e Pikes Peak): `AC_AB_START_L/R` dopo la partenza, `AC_AB_FINISH_L/R`
prima della fine e `AC_HOTLAP_START_0` dietro la via; nessuna porta `AC_TIME_n`. Il
sottocomando `road` fa lo stesso per ogni strada aperta (via a 40 m, arrivo 30 m prima
della fine) e tiene `AC_TIME_0` solo per i circuiti chiusi. Il vecchio avviso
`ROAD_OPEN_TIMING` non esiste più.

## 9.9 Validazione

Prima di scrivere qualsiasi file, [`validate_document()`](../../src/ac_track_exporter/validation/rules.py#L213)
controlla documento e metadati; l'adapter aggiunge al medesimo `Report` i controlli che
richiedono Blender (unità della scena, immagini non salvate, oggetti senza materiale).

| Gravità | Effetto |
|---|---|
| ERROR | export interrotto (`ExportAborted`), nessun file scritto |
| WARNING | export eseguito, da controllare |
| HINT | solo un suggerimento |

I gruppi di codici: metadati (`META_*`, `KN5_VERSION`), helper (`HELPER_*`), superfici
(`SURF_*`), mesh e geometria (`MESH_*`, `GEO_*`, `SCALE_*`, `NAME_CHARS`), materiali e
texture (`MAT_*`, `TEX_*`), strade OSM (`OSM_*`, `CL_*`, `ROAD_*`) e il controllo finale
`SELFCHECK` (il KN5 riletto ha conteggi diversi da quelli scritti: indicherebbe un bug del
writer, [pipeline.py:52-57](../../src/ac_track_exporter/pipeline.py#L52)). Elenco completo con
le regole: [docs/validation-rules.md](../validation-rules.md).

Esito della build di Mizzole: **0 errori**, 4 avvisi `GEO_SPLIT` (`CONTEXT_vines` e tre mesh
di boschi di sfondo superano 65.536 vertici e vengono divise), più i suggerimenti
`HELPER_HOTLAP_MISSING`, `HELPER_ORIENTATION` e `TEX_PNG`
([rapporto del 5 dicembre](../test-reports/2026-12-04-surfaces-olives-walls.md)).

Il writer ha poi controlli suoi, indipendenti dal validatore: nomi di texture e materiali
unici, texture referenziate esistenti, indici nel limite, numeri finiti, versione 5
([writer.py:24-66](../../src/ac_track_exporter/kn5/writer.py#L24), [binary.py](../../src/ac_track_exporter/kn5/binary.py)).
Il file viene costruito tutto in memoria e poi scritto, così un export fallito non lascia un
KN5 troncato.

## 9.10 Determinismo e file golden

Lo stesso `Kn5Document` produce sempre gli stessi byte: nessuna data, ordine fisso (texture,
materiali e oggetti per nome, poi gli helper), nessuna dipendenza dall'ordine dei dizionari
([writer.py:1-6](../../src/ac_track_exporter/kn5/writer.py#L1)). Questo permette i test
golden ([ADR 0008](../decisions/0008-golden-file-testing.md)):

- `tests/golden/actx_demo_ring.kn5` e `actx_demo_ring.summary.json`: il circuito demo deve
  serializzarsi esattamente in quei byte (confronto SHA-256) e con quella struttura
  ([tests/integration/test_golden.py](../../tests/integration/test_golden.py));
- `tests/unit/test_writer.py`: byte attesi scritti a mano, indipendenti dal writer, per non
  fidarsi di un golden rigenerato da un writer già sbagliato;
- i golden si rigenerano solo con `scripts/update_golden.py`, e solo per un cambio di formato
  voluto, annotato nel [CHANGELOG](../../CHANGELOG.md).

La scenografia della build usa generatori casuali con seme fisso. Verificato il 5 dicembre
2026, prima della correzione delle buche (che ha portato il KN5 a 98.197.732 byte): tre build complete di Mizzole (una dai dati esterni, due dal solo repository con
`projects/mizzole-castagne.json`) danno KN5 della **stessa dimensione** (98.195.004 byte),
con gli stessi nodi, materiali, texture e 472.140 triangoli, ma **hash diversi**: circa 4 KB
su 98 MB differiscono nell'ultima cifra di alcuni valori in virgola mobile, calcolati da
Blender in parallelo. Le differenze sono invisibili; per controllare un'installazione si
confronta quindi l'hash con quello del pacchetto installato (`ac_track_exporter.json` o
`release/SHA256SUMS.txt`), non con quello di una build nuova.

## 9.11 La cartella del tracciato

`write_package()` scrive questa cartella in `<output_dir>/<slug>/`
([package.py:78-138](../../src/ac_track_exporter/track/package.py#L78)); la build di Mizzole
aggiunge `extension/ext_config.ini`:

```text
actx_mizzole_castagne/
├── actx_mizzole_castagne.kn5
├── data/
│   ├── surfaces.ini
│   └── map.ini
├── extension/
│   └── ext_config.ini
├── ui/
│   ├── ui_track.json
│   ├── preview.png
│   └── outline.png
├── map.png
└── ac_track_exporter.json
```

| File | Prodotto da | Chi lo legge e per cosa |
|---|---|---|
| `actx_mizzole_castagne.kn5` | `write_kn5` | **AC**: modello 3D, fisica (dai nomi delle mesh), posizioni di partenza e cronometraggio. Con un solo KN5 dal nome uguale alla cartella non serve `models.ini` |
| `data/surfaces.ini` | [surfaces.py](../../src/ac_track_exporter/track/surfaces.py) | **AC**: attrito, damping, suoni, effetti al volante e validità per il giro di ogni chiave. Sezioni `[SURFACE_0..2]` ordinate per chiave: `GRASS`, `ROAD`, `VERGE` |
| `extension/ext_config.ini` | [build_real_road.py](../../scripts/build_real_road.py) e [mizzole_lighting.py](../../src/ac_track_exporter/track/mizzole_lighting.py) | **CSP** (ignorato senza CSP): `[GRASS_FX]` erba 3D sui prati, `[RAIN_FX]` superfici che si bagnano e niente pozzanghere, `[MATERIAL_ADJUSTMENT_0]` lucentezza dell'asfalto, `[LIGHT_POLLUTION]` di Verona, condizioni sul sole, una luce per lampione e lucetta, fuochi e fumogeni dei tifosi ([cap. 7](07-scenografia.md) §7.12) |
| `ui/ui_track.json` | [ui.py](../../src/ac_track_exporter/track/ui.py) | **AC e Content Manager**: nome, descrizione con attribuzioni, tag, paese, città, `length` "7387", `width` "4.2-9.8", `pitboxes` "1", `run` "A to B", autore, versione. `length`, `width` e `pitboxes` sono stringhe. `geotags` (`["45.486085 N", "11.082858 E"]`, forma Kunos, da `format_geotags`) è l'origine della linea centrale: **CSP e Sol** lo usano per sole, luna e fuso orario |
| `ui/preview.png` | segnaposto nella build; nel rilascio un render ([make_release.py](../../scripts/make_release.py) `--preview`) | **AC e CM**: immagine nella scelta del tracciato |
| `ui/outline.png` | disegnato dall'alto dalle mesh `ROAD` (512 px, sfondo trasparente) | **AC e CM**: contorno del tracciato nel menu |
| `map.png` | come sopra, 1024 px (lato lungo), margine 20 px, carreggiata ingrossata di 2 px per lato perché resti leggibile su 7 km | **AC**: app della mappa in gioco |
| `data/map.ini` | `render_map_ini` in [package.py](../../src/ac_track_exporter/track/package.py), con lo stesso riquadro di `map.png` (`images.top_down_frame`) | **AC**: allinea `map.png` al mondo. `[PARAMETERS]` con `WIDTH`/`HEIGHT` (pixel), `MARGIN` 20, `SCALE_FACTOR` (metri per pixel), `MAX_SIZE` 1024, `X_OFFSET`/`Z_OFFSET` (pixel = (X o Z del mondo + offset) / scala), `DRAWING_SIZE` 10. Stesse chiavi delle mappe Kunos e dei mod di cronoscalata. Scritto solo se c'è almeno una mesh `ROAD` |
| `ac_track_exporter.json` | manifest | **solo il progetto**: generatore, versione, slug, versione KN5, segnaposto, SHA-256 di ogni file. AC e CM lo ignorano (ipotesi: file sconosciuti nella cartella non danno problemi) |

I PNG generati portano nel blocco `tEXt` il commento `placeholder generated by
ac_track_exporter` ([images.py:17](../../src/ac_track_exporter/track/images.py#L17)) e sono
elencati in `placeholders` nel manifest. Quando un render sostituisce `ui/preview.png`
(`make_release.py --preview` o `finalize_real_road.py`), il file esce dall'elenco e gli hash
vengono ricalcolati.

Il manifest serve a due cose: riconoscere le cartelle create dal progetto (solo quelle possono
essere sostituite, sia da `write_package` sia da `install`) e verificare l'integrità dei file.
Il file stesso non compare nell'elenco degli hash.

## 9.12 Installare il tracciato

> Prima di installare o sostituire il tracciato, **chiudi Assetto Corsa**: non copiare file
> mentre `acs.exe` è in esecuzione. In PowerShell: `Get-Process acs -ErrorAction SilentlyContinue`
> non deve restituire nulla.

### Con Content Manager o a mano

Il modo più semplice è quello del [LEGGIMI del rilascio](../../release/LEGGIMI.md): trascina
`actx_mizzole_castagne.zip` sulla finestra di Content Manager, oppure estrai la cartella
`actx_mizzole_castagne` in `<cartella AC>\content\tracks\`, controllando che il percorso finale
sia `content\tracks\actx_mizzole_castagne\actx_mizzole_castagne.kn5`. Per aggiornare, sostituisci
la cartella intera.

### Con la CLI del progetto

Il comando `install` ([track/install.py](../../src/ac_track_exporter/track/install.py)) è
pensato per chi ricostruisce il tracciato e lo prova spesso. Funziona su qualsiasi cartella con
il manifest: quella della build o quella estratta dallo zip.

```powershell
# 1. Piano (dry run): non tocca nulla, stampa le azioni con il prefisso PLAN
.\.venv\Scripts\python.exe -m ac_track_exporter.cli install build\mizzole-castagne\actx_mizzole_castagne `
    --tracks-dir "<cartella AC>\content\tracks" --backup-dir ac_backups --overwrite

# 2. Esecuzione, solo dopo aver letto il piano e chiuso il gioco
.\.venv\Scripts\python.exe -m ac_track_exporter.cli install build\mizzole-castagne\actx_mizzole_castagne `
    --tracks-dir "<cartella AC>\content\tracks" --backup-dir ac_backups --overwrite --apply
```

`--overwrite` serve solo se il tracciato è già installato; senza `--apply` è sempre un dry run.
Le regole ([install.py:1-13](../../src/ac_track_exporter/track/install.py#L1)):

- `--tracks-dir` deve esistere e chiamarsi `tracks` dentro una cartella `content`;
- la cartella del pacchetto deve avere un manifest con lo stesso slug del suo nome;
- una cartella già presente in `content\tracks` **senza** il nostro manifest non viene mai toccata;
- una nostra installazione precedente viene sostituita solo con `--overwrite`, dopo averla
  spostata in `<backup-dir>\<slug>-AAAAMMGG-hhmmss`;
- il backup deve stare **fuori** da `content\tracks` (altrimenti comparirebbe in gioco come
  un secondo tracciato);
- la copia avviene prima in una cartella temporanea `.<slug>.installing` accanto alla
  destinazione e poi viene rinominata; se qualcosa va storto, il backup viene rimesso al suo
  posto.

Per tornare alla versione precedente basta, a gioco chiuso, sostituire la cartella installata
con quella in `ac_backups`.

### Verificare l'installazione

Lo zip del rilascio si controlla con `SHA256SUMS.txt` (vedi [LEGGIMI](../../release/LEGGIMI.md)).
I singoli file installati si controllano con il manifest:

```powershell
$pkg = "<cartella AC>\content\tracks\actx_mizzole_castagne"
$m = Get-Content "$pkg\ac_track_exporter.json" -Raw | ConvertFrom-Json
$m.files.PSObject.Properties | ForEach-Object {
  $h = (Get-FileHash (Join-Path $pkg $_.Name) -Algorithm SHA256).Hash.ToLower()
  if ($h -eq $_.Value) { "OK       $($_.Name)" } else { "DIVERSO  $($_.Name)" }
}
```

Devono comparire sette righe `OK` (KN5, `surfaces.ini`, `ext_config.ini`, `map.png`,
`outline.png`, `preview.png`, `ui_track.json`).

## 9.13 Cosa manca per un tracciato AC completo

Il pacchetto basta per guidare da soli in Pratica. Mancano, rispetto a un tracciato Kunos o a
un mod rifinito:

| Mancante | Effetto | Note |
|---|---|---|
| `ai/fast_lane.ai`, `ai/pit_lane.ai` | niente avversari IA, niente linea ideale di guida; secondo la comunità servono anche ad alcune funzioni di sessione | si registrano in gioco; formato non documentato nel progetto ([track-folder-structure.md](../track-folder-structure.md), sezione "ai") |
| `data/cameras.ini` e simili | nessuna telecamera TV per i replay | non generati |
| `data/lighting.ini`, `data/groove.ini`, `data/audio_sources.ini` | valori predefiniti del gioco | non generati |
| più `AC_PIT_n` / `AC_START_n` | una sola auto per sessione (`pitboxes: 1`) | |
| texture DDS con mipmap | caricamento più pesante, possibile aliasing a distanza | [ADR 0005](../decisions/0005-textures-and-dds.md) |
| LOD (`lodIn`/`lodOut`) | tutta la scenografia è sempre disegnata | tutti i nodi hanno 0/0 |
| larghezze misurate | larghezze stimate dalle classi regionali, × 1,5 | [cap. 4](04-dati-e-fonti.md) |

## 9.14 L'add-on Blender

Il pacchetto `ac_track_exporter` è anche un add-on Blender (minimo 4.2): `bl_info` e
`register()` in [`__init__.py`](../../src/ac_track_exporter/__init__.py) per l'installazione
classica, [blender_manifest.toml](../../src/ac_track_exporter/blender_manifest.toml) per il
sistema "estensioni" di Blender 4.2+ (id `ac_track_exporter`, versione 0.1.0, licenza
GPL-3.0-or-later, permesso di scrivere file nelle cartelle scelte).

### Installazione

```powershell
# dalla radice del repository: crea dist\ac_track_exporter-0.1.0.zip
& "<cartella Blender>\blender.exe" --command extension build --source-dir src/ac_track_exporter --output-dir dist
```

Poi in Blender: *Modifica → Preferenze → Estensioni*, menu a tendina in alto a destra,
*Installa da disco…*, scegli lo zip. Da riga di comando dovrebbe bastare
`blender --command extension install-file --repo user_default --enable dist\ac_track_exporter-0.1.0.zip`
(sintassi da verificare con `--help`; il comando `install-file` è stato provato il 1° dicembre
su una cartella utente temporanea, [testing-strategy.md](../testing-strategy.md)). Con
`windows.ps1` lo zip si ricostruisce con `.\windows.ps1 Addon`.

### Il pannello

Vista 3D → barra laterale (`N`) → scheda **AC Track**
([panels.py](../../src/ac_track_exporter/addon/panels.py), [properties.py](../../src/ac_track_exporter/addon/properties.py)):

| Campo / pulsante | Cosa fa |
|---|---|
| Config JSON | `ac_track.json` facoltativo; se impostato, sostituisce i campi sotto (sezioni `track`, `surfaces`, `materials`) |
| Slug, Name, Author, Description, Pit boxes | metadati del tracciato |
| Output folder (`//ac_export`) | dove viene costruita la cartella del tracciato (non la cartella del gioco) |
| Replace previous build | ricostruisce la cartella se è stata creata dall'add-on |
| **Validate Track** | `ac_track.validate`: raccolta + validazione, nessun file scritto |
| **Export KN5** | `ac_track.export`: validazione e cartella completa |
| AC content/tracks, Backup folder (`//ac_backups`) | destinazione e backup per l'installazione |
| **Install/Test in Assetto Corsa** | `ac_track.install`: finestra con "Dry run" (attivo di default) e "Replace my previous install"; stesse regole della CLI |

Gli operatori sono sottili involucri della stessa pipeline usata dalla build
([operators.py](../../src/ac_track_exporter/addon/operators.py)). Il percorso dei tracciati di
AC viene salvato nel `.blend`: non pubblicare `.blend` con percorsi personali.

### Limiti con il progetto di Mizzole

Esportare `actx_mizzole_castagne.blend` dal pannello **non** riproduce il KN5 del rilascio,
perché alcune modifiche la build le fa sul `Kn5Document` e non sulla scena:

- senza un `ac_track.json` che definisca la superficie `VERGE`, la validazione si ferma con
  `SURF_UNKNOWN_KEY` sulle banchine; anche `GRASS` tornerebbe ai valori predefiniti (0.60,
  damping 0.10) invece di 0.74;
- tutti i materiali escono `ksPerPixel` opachi: niente `ksPerPixelAT` né alpha-to-coverage per
  alberi, cespugli, viti e recinzioni. La sezione `materials` di `ac_track.json` può cambiare
  shader e proprietà, ma non blend mode e alpha test
  ([blender_adapter.py:93-113](../../src/ac_track_exporter/addon/blender_adapter.py#L93));
- `1WALL_proxy` resta renderizzabile: con il suo materiale trasparente non più "alpha
  tested", le pareti di collisione rischiano di comparire come sagome scure (era il difetto
  visto nelle prime prove);
- `extension/ext_config.ini` non viene scritto.

Per rifare il tracciato si rilancia la build ([cap. 5](05-costruire-il-tracciato.md)); come
modificare il `.blend` e riesportarlo è spiegato nel [cap. 8](08-progetto-blender.md).
Il pannello mostra ancora la scritta "Experimental: not verified in-game yet", che risale a
prima delle prove in gioco.

## 9.15 Le fonti usate per capire il formato

Kunos non pubblica una specifica del KN5. Il layout è stato ricavato leggendo implementazioni
open source e poi riscritto da zero; nessun codice è stato copiato
([docs/source-research.md](../source-research.md), ricognizione del 1° dicembre 2026):

| Fonte | Licenza | Uso |
|---|---|---|
| moppius/blender-assetto-corsa-tools (exporter Blender, deriva dal lavoro del 2014 di T. Hagnhofer) | GPL-3.0 | studiata: layout v5, assi, UV, divisione oltre 65.536 vertici, nomi `AC_*` |
| I-Rinka/blender-assetto-corsa-tools (fork) | GPL-3.0 | studiata: conferma il layout v5 |
| gro-ove/actools (codice di Content Manager) | Ms-PL | studiata come riferimento principale del layout (v5/v6, stringhe, matrici); incompatibile con GPL per la copia, quindi nessuna copia |
| semiloker/assetto-corsa-gltf (reader) | MIT | studiata: `depthMode` a 32 bit, campo extra della v6, marcatore di cifratura CSP, assi |
| KinG-InFeT/blender-assetto-corsa-track-generator | Apache-2.0 | studiata: file del circuito, `surfaces.ini` senza `WALL`, UV `1 − v`, orientamento degli helper |
| RaduMC/kn5-converter, leBluem/ac_tools_cmd, ksEditorAt | nessuna licenza / binari modificati di uno strumento Kunos | escluse: né riusate né eseguite |
| Guide di assettocorsamods.net (nomi `1ROAD`, `AC_START_0`, chiavi di `surfaces.ini`) | pagine web | consultate; informazioni marcate "probabili" |
| `data/surfaces.ini` dei tracciati installati (ADR 0015) | contenuti Kunos | solo letti per confrontare i valori; nulla copiato nel repository |

Il reader del progetto è scritto indipendentemente dal writer, così che uno stesso errore non
possa nascondersi in entrambi; rifiuta i KN5 cifrati da CSP e non prova mai a decifrarli
([reader.py:182-184](../../src/ac_track_exporter/kn5/reader.py#L182)).

## 9.16 Documenti da aggiornare

- [docs/kn5-format.md](../kn5-format.md): l'avviso iniziale ("nessun file prodotto da questo
  progetto è stato ancora caricato in Assetto Corsa") è superato; il punto aperto 8
  (`isRenderable = false`) resta aperto: per prudenza la build usa anche un materiale invisibile.
- [docs/coordinate-conversion.md](../coordinate-conversion.md) §5: non descrive la rotazione di
  180° degli helper di partenza introdotta nella build.
- [docs/track-folder-structure.md](../track-folder-structure.md): `extension/ext_config.ini` è
  ora prodotto; le dimensioni e i segnaposto delle immagini sono invece ancora corretti.
- [docs/validation-rules.md](../validation-rules.md): il suggerimento `HELPER_ORIENTATION` viene
  ancora emesso sempre, anche dove l'orientamento è stato corretto.
