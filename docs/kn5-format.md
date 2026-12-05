# Formato KN5 — specifica di lavoro

> Stato: **parziale**. Il layout dei campi usati da un circuito statico è
> concorde in quattro implementazioni indipendenti, ma **nessun file prodotto da
> questo progetto è stato ancora caricato in Assetto Corsa**. Alcuni campi hanno
> semantica sconosciuta (vedi §10). Il formato **non** è da considerarsi
> completamente documentato.

## 0. Fonti e livelli di certezza

| Sigla | Fonte | Commit esaminato | Natura |
|---|---|---|---|
| MOP | `moppius/blender-assetto-corsa-tools` (`exporter/*.py`, derivato dall'exporter 2014 di T. Hagnhofer) | `5f0c163` (2022-01-02) | writer v5, usato dalla comunità per circuiti |
| RIN | `I-Rinka/blender-assetto-corsa-tools` (fork di MOP) | `0c75b3d` (2026-07-07) | writer v5, identico a MOP nel layout |
| ACT | `gro-ove/actools` `AcTools/Kn5File/*` (codice di Content Manager) | `e5e5c94` (2026-06-17) | reader + writer completi, v5/v6, skinned |
| SEM | `semiloker/assetto-corsa-gltf` `src/acgltf/kn5.py` | `9ab1438` (2026-09-20) | reader v5/v6 testato dall'autore su 219 auto Kunos |
| KIN | `KinG-InFeT/blender-assetto-corsa-track-generator` `scripts/export_kn5.py` | `419d3d7` (2026-03-03) | writer v6 per circuiti, dichiarato funzionante in gioco dall'autore |

Gli URL completi e le licenze sono in [source-research.md](source-research.md).
Nessun codice è stato copiato da queste fonti: sono state usate per ricavare il
layout, poi implementato da zero.

Livelli di certezza usati in questo documento:

- **C — concorde**: almeno due fonti indipendenti (scritte da autori diversi)
  concordano e i nostri test di round-trip lo coprono. *Non* implica una verifica
  in gioco.
- **P — probabile**: una sola fonte, oppure fonti concordi su layout ma non su semantica.
- **H — ipotesi**: dedotto, non osservato direttamente.
- **U — sconosciuto**.

Colonna "Test": dove il campo è verificato nel repository (`W` = byte attesi
costruiti a mano in `tests/unit/test_writer.py`; `R` = round-trip in
`tests/unit/test_reader.py` / `tests/integration/test_demo_package.py`;
`G` = golden; `GAME` = verifica in gioco, **pendente** per tutti i campi).

## 1. Codifica dei tipi

| Tipo | Dimensione | Codifica | Fonte | Cert. | Test |
|---|---|---|---|---|---|
| byte order | — | little-endian | ACT (BinaryWriter .NET), MOP (`struct` nativo su x86), SEM `<` | C | W |
| `i32` / `u32` | 4 | complemento a due / senza segno | ACT, SEM | C | W |
| `u16` | 2 | senza segno | ACT, SEM, MOP | C | W |
| `u8` | 1 | | ACT, SEM | C | W |
| `bool` | 1 | 0 = falso, 1 = vero | ACT (`ReadBoolean`), MOP (`?`) | C | W |
| `f32` | 4 | IEEE-754 single | tutte | C | W |
| `vec2/3/4` | 8/12/16 | f32 consecutivi x,y,z,w | tutte | C | W |
| `string` | 4+n | `i32` lunghezza in **byte** + UTF-8 senza terminatore | ACT (`ExtendedBinaryWriter.Write(string)` sovrascrive il 7-bit di .NET), MOP, SEM, KIN | C | W |
| `count` | 4 | numero di elementi; ACT lo scrive come `int32`, i reader come `uint32` | ACT, SEM | C (layout) | W |

Il nostro writer limita i `count` a 0..2³¹−1 perché le due interpretazioni coincidano.
Il nostro writer rifiuta NaN/∞ (il comportamento del motore con NaN è sconosciuto).

## 2. Header

| # | Campo | Tipo | Dim. | Significato | Fonte | Cert. | Test |
|---|---|---|---|---|---|---|---|
| 1 | magic | 6 byte ASCII | 6 | `sc6969`, senza prefisso di lunghezza | ACT, MOP, SEM, KIN | C | W |
| 2 | version | i32 | 4 | 5 (ACT `Kn5ActualVersion = 5`, MOP) oppure 6 (KIN) | ACT, SEM | C | W |
| 3 | extra | i32 | 4 | **solo se version > 5**. Significato ignoto; KIN scrive 0 | ACT (`Kn5Header.Extra`), SEM | C layout / U semantica | R |

Decisione: scriviamo solo v5 ([ADR 0002](decisions/0002-kn5-v5-first-target.md)); il reader legge v5 e v6.

## 3. Sezione texture

`count` texture, poi per ciascuna:

| # | Campo | Tipo | Significato | Fonte | Cert. | Test |
|---|---|---|---|---|---|---|
| 1 | active | i32 | 1 = attiva. Valori diversi mai osservati nelle fonti | ACT (`Active ? 1 : 0`), MOP, KIN | C layout / P semantica | W |
| 2 | name | string | nome usato dai mapping dei materiali | tutte | C | W, R |
| 3 | size | count | lunghezza del blob in byte | tutte | C | W |
| 4 | data | byte[size] | file immagine completo (DDS o PNG), **non** pixel grezzi | MOP (incorpora PNG/DDS), KIN (PNG) | C (PNG e DDS accettati dagli strumenti) / P (PNG in gioco) | W |

Note:
- Il motore probabilmente decodifica in base al contenuto (DDS/PNG). Usiamo
  comunque nomi con estensione coerente (`road.png`). Cert.: H.
- Mipmap: un PNG non ha mipmap. Il rendering a distanza potrebbe mostrare aliasing. Vedi [ADR 0005](decisions/0005-textures-and-dds.md).

## 4. Sezione materiali

`count` materiali, poi per ciascuno:

| # | Campo | Tipo | Significato | Fonte | Cert. | Test |
|---|---|---|---|---|---|---|
| 1 | name | string | | tutte | C | W, R |
| 2 | shader | string | es. `ksPerPixel` | tutte | C | W |
| 3 | blendMode | u8 | 0 Opaque, 1 AlphaBlend, 2 AlphaToCoverage | ACT enum, MOP | C | W |
| 4 | alphaTested | bool | | ACT, MOP, SEM | C | W |
| 5 | depthMode | **i32** | 0 Normal, 1 NoWrite, 2 Off. Errore comune: leggerlo come byte (SEM) | ACT, MOP, SEM | C | W |
| 6 | propCount | count | | tutte | C | W |
| 6.x | prop.name | string | es. `ksDiffuse` | tutte | C | W |
| 6.x | prop.valueA | f32 | | ACT, MOP | C | W |
| 6.x | prop.valueB | vec2 | | ACT, MOP | C | W |
| 6.x | prop.valueC | vec3 | | ACT, MOP | C | W |
| 6.x | prop.valueD | vec4 | | ACT, MOP | C | W |
| 7 | mapCount | count | | tutte | C | W |
| 7.x | sampler | string | es. `txDiffuse` | tutte | C | W, R |
| 7.x | slot | i32 | indice dello slot; le fonti assegnano 0,1,2… in ordine | ACT, MOP | C layout / P semantica | W |
| 7.x | texture | string | nome di una texture della §3 | tutte | C | W, R |

Ogni proprietà occupa quindi `string + 40 byte` (10 f32).

**Differenza osservata**: KIN scrive i campi 3–4 come un singolo `i16` a 0 e
`depthMode` solo se `version > 4`. In v5/v6 i byte risultanti sono identici
(due byte a zero). Il vincolo "solo se version > 4" non trova riscontro in
ACT/SEM: lo registriamo come ipotesi non verificata e non supportiamo v4.

Proprietà del preset `ksPerPixel` usato dall'MVP (`kn5/presets.py`): ksAmbient
0.4, ksDiffuse 0.4 (default MOP), ksSpecular 0, ksSpecularEXP 1, ksEmissive (0,0,0),
ksAlphaRef 0. Questa lista di proprietà è **P**: verifica visiva in gioco pendente.

## 5. Albero dei nodi (struttura ricorsiva)

Dopo i materiali segue **un solo** nodo radice. Ogni nodo serializza i propri
figli subito dopo i propri dati (pre-ordine, profondità prima). Non esistono
offset né tabelle: l'unico modo di trovare il nodo N è leggere tutti i precedenti.
Dopo l'ultimo nodo il file termina (ACT, MOP). File cifrati CSP aggiungono un
trailer (`__AC_SHADERS_PATCH_KN5ENC_v1__`, SEM): il nostro reader li rifiuta.

Intestazione comune a tutti i nodi:

| # | Campo | Tipo | Significato | Fonte | Cert. | Test |
|---|---|---|---|---|---|---|
| 1 | class | i32 | 1 Dummy (ACT: `Base`), 2 Mesh, 3 SkinnedMesh | ACT, MOP, SEM, KIN | C | W |
| 2 | name | string | | tutte | C | W, R |
| 3 | childCount | count | per Mesh/Skinned sempre 0 nelle fonti; MOP solleva errore se una mesh ha figli | ACT, MOP | C | W, R |
| 4 | active | bool | | ACT, MOP, SEM | C layout / P semantica | W |

## 6. Tipi di nodo

### 6.1 Dummy (class 1)

| # | Campo | Tipo | Dim. | Fonte | Cert. | Test |
|---|---|---|---|---|---|---|
| 5 | transform | 16 × f32 | 64 | ACT, MOP, SEM, KIN | C | W |

### 6.2 Matrice di trasformazione

- 16 f32 in ordine `M11 M12 M13 M14 M21 … M44` (ACT `ExtendedBinaryWriter.Write(Mat4x4)`).
- Convenzione DirectX **row-vector** (`p' = p · M`): la traslazione sta in
  `M41 M42 M43` = indici **12, 13, 14** (ACT). MOP scrive `matrix[col][row]` di
  una matrice Blender (column-vector), cioè la trasposta: stesso risultato. SEM
  osserva che il layout coincide byte per byte con il column-major di glTF. Cert.: **C**.
- Spazio: trasformazione **locale** rispetto al genitore (MOP usa
  `matrix_local`). Cert.: P. L'MVP la usa solo per gli helper, figli diretti
  della radice con radice identità, quindi locale e mondo coincidono.
- Test: `tests/unit/test_coords.py` (posizione della traslazione, coerenza con la conversione dei punti).

### 6.3 Mesh statica (class 2)

| # | Campo | Tipo | Dim. | Significato | Fonte | Cert. | Test |
|---|---|---|---|---|---|---|---|
| 5 | castShadows | bool | 1 | | ACT, MOP, SEM | C layout / P semantica | W |
| 6 | isVisible | bool | 1 | | ACT, MOP | C / P | W |
| 7 | isTransparent | bool | 1 | ordinamento per trasparenza | ACT, MOP | C / P | W |
| 8 | vertexCount | count | 4 | | tutte | C | W, R |
| 9 | vertices | 11 f32 × n | 44·n | `pos.xyz, normal.xyz, uv.xy, tangent.xyz` | tutte | C | W, R |
| 10 | indexCount | count | 4 | multiplo di 3 (lista di triangoli) | tutte | C | W, R |
| 11 | indices | u16 × n | 2·n | ⇒ max 65 536 vertici per nodo | tutte | C | W, R |
| 12 | materialId | u32 | 4 | indice in §4 | ACT, MOP, SEM | C | W, R |
| 13 | layer | u32 | 4 | semantica ignota; tutte le fonti scrivono 0 di default | ACT, MOP | C layout / U semantica | W |
| 14 | lodIn | f32 | 4 | distanza di comparsa (m) | ACT, MOP | C / P | W |
| 15 | lodOut | f32 | 4 | distanza di scomparsa (m); **0 = nessun limite** (KIN scrive 0,0 su circuiti funzionanti) | ACT, MOP, KIN | C layout / H "0 = infinito" | W |
| 16 | bsCenter | vec3 | 12 | centro della bounding sphere, spazio del nodo | ACT, MOP, KIN | C layout / P spazio | W |
| 17 | bsRadius | f32 | 4 | raggio | ACT, MOP, KIN | C | W |
| 18 | isRenderable | bool | 1 | | ACT, MOP | C / P | W |

Vertici:
- Posizioni nello spazio del nodo genitore (la mesh non ha trasformazione propria). L'MVP le scrive in spazio mondo AC, sotto una radice identità.
- UV: convenzione DirectX (origine in alto a sinistra). Da Blender: `v' = 1 − v`
  (KIN). MOP usa `−v`, equivalente con indirizzamento WRAP. Cert.: P.
- Tangente: vec3, nessuna componente di handedness (SEM). Cert.: C.
- Winding: SEM ha misurato volumi con segno positivo su mesh chiuse, quindi
  frame destrorso con winding CCW. MOP e KIN mantengono l'ordine ciclico di Blender
  dopo la conversione degli assi (una rotazione propria). Cert.: P. Verifica in
  gioco (assenza di facce invisibili) pendente.

Bounding sphere: MOP usa `max(semiestensione) × 2` (sovrastima), KIN il centro
dell'AABB più la distanza massima. Noi usiamo il metodo KIN: racchiude sempre tutti i punti
(`tests/unit/test_geometry.py`). Una sfera troppo piccola causerebbe culling
errato. Una troppo grande costa solo prestazioni.

### 6.4 Mesh skinned (class 3) — fuori dall'MVP

| # | Campo | Tipo | Fonte | Cert. |
|---|---|---|---|---|
| 5–7 | castShadows, isVisible, isTransparent | bool×3 | ACT, SEM | C |
| 8 | boneCount | count | ACT, SEM | C |
| 8.x | bone.name, bone.transform | string, 16 f32 | ACT, SEM | C |
| 9 | vertexCount | count | ACT, SEM | C |
| 10 | vertices | (11 f32 + 4 f32 pesi + 4 f32 indici osso) × n = 76·n byte | ACT (`Weights`, `Indices`), SEM (`fn(4); fn(4)`) | C layout / P tipo degli indici (f32) |
| 11–12 | indexCount, indices u16 | | ACT, SEM | C |
| 13 | materialId | u32 | ACT, SEM | C |
| 14 | layer | u32 | ACT, SEM | C |
| 15 | 8 byte | ignoti ("MisteryBytes" in ACT); probabilmente lodIn/lodOut | ACT, SEM | U |
| — | **nessuna** bounding sphere né isRenderable | | SEM: leggerli "desincronizza tutto l'albero" | C |

Il nostro reader salta i nodi skinned per poter ispezionare file di terzi
posseduti dall'utente. Il writer non li supporta.

## 7. Limiti dimensionali e memoria

| Limite | Valore | Origine | Cert. |
|---|---|---|---|
| Vertici per nodo mesh | 65 536 | indici `u16` | C |
| Indici per nodo | 2³¹−1 (count) | formato; nella pratica limitato dai vertici | C |
| Dimensione file | nessun campo di dimensione globale; blob texture ≤ 2³¹−1 | formato | C |
| Lunghezza stringhe | il formato ammette 2³¹−1. Il nostro writer limita a 65 535 byte per sicurezza | scelta nostra | — |
| Memoria del writer | il file è costruito interamente in RAM (`BytesIO`) e poi scritto in modo atomico. Per circuiti da centinaia di MB servirà uno streaming writer ([roadmap](roadmap.md)) | scelta nostra | — |
| Memoria del reader | carica tutto il file. Con `keep_geometry=False` scarta vertici e indici | scelta nostra | — |

Mesh oltre i 65 536 vertici vengono suddivise in `<nome>_SUB<n>` (come MOP/RIN).
Il suffisso `_SUB` imita ciò che si osserva nei KN5 prodotti da ksEditor per mesh multi-materiale
(cert. **H**: non abbiamo un file ksEditor da confrontare). La chiave di superficie
non cambia perché termina al primo `_`.

## 8. Differenze tra ksEditor ed exporter alternativi

| Aspetto | ksEditor (Kunos) | MOP/RIN | KIN | Questo progetto |
|---|---|---|---|---|
| Versione | sconosciuta (nessun file disponibile localmente) | 5 | 6 (extra=0) | 5 |
| Nome radice | probabilmente nome del file FBX (H) | `BlenderFile` | slug | slug |
| Gerarchia | preservata dal FBX (P) | preservata, con un nodo wrapper per mesh con genitore | piatta | piatta (MVP) |
| Spazio vertici | locale al nodo (P) | mondo | mondo | mondo (MVP) |
| Texture | DDS (P) | PNG/DDS dal blend | PNG | PNG (MVP) |
| Helper AC_* | dummy (P) | dummy | dummy + mesh box visibile | dummy |
| Materiali multipli | figli `_SUB<n>` (H) | più nodi con lo stesso nome | un nodo per slot | `_SUB<n>` |
| Persistenza materiali | file `.fbx.ini` | `settings.json` | codice | `ac_track.json` |

Le colonne ksEditor restano ipotesi finché non disponiamo di un KN5 di prova
generato da ksEditor a partire da un FBX **nostro** ([testing-strategy.md](testing-strategy.md) §5).

## 9. Ordine di scrittura deterministico

Texture ordinate per nome, materiali ordinati per nome, oggetti ordinati per nome,
poi gli helper. Nessun timestamp. Stesso documento ⇒ stessi byte (test `G`).

## 10. Campi e comportamenti sconosciuti (lista aperta)

1. `extra` dell'header v6 (§2).
2. `layer` (§6.3).
3. Se `lodOut = 0` significhi davvero "nessun limite" (H, supportato dall'uso di KIN).
4. Gli 8 byte finali delle mesh skinned (§6.4).
5. Valori di `active` della texture diversi da 0/1.
6. Se il motore richieda un nome di radice particolare.
7. Se un nodo `active = false` venga caricato ma nascosto, o ignorato.
8. Effetto di `isRenderable = false` sulle mesh di sola collisione (candidato per mesh fisiche invisibili).
9. Tolleranza del motore verso NaN, mesh vuote e materiali senza texture.
