# 7. Scenografia

Questo capitolo descrive tutto ciò che sta **intorno** all'asfalto: terreno, prati, alberi,
ulivi, siepi, case, muri a secco, guardrail, recinzioni, arredo stradale, segnaletica
orizzontale, orizzonte, collisioni invisibili, superfici fisiche e configurazione di
Custom Shaders Patch (CSP). Per come nasce la strada (linea d'asse, quote, larghezze) vedi
[05-costruire-il-tracciato.md](05-costruire-il-tracciato.md); per il formato dei file di
rilievo Street View vedi [11-file-di-rilievo.md](11-file-di-rilievo.md); per il KN5 e il
pacchetto vedi [09-formato-kn5-e-pacchetto-ac.md](09-formato-kn5-e-pacchetto-ac.md).

![Via della Torre ricostruita: bordi bianchi, guardrail, bosco e prati](img/anteprima-via-della-torre.jpg)

La scenografia è prodotta da **adapter**: moduli Python che lavorano dentro Blender 4.5
(pacchetto `ac_track_exporter.addon`) più alcuni moduli puri in `ac_track_exporter.track`
che generano texture, segnaletica e configurazioni. Nessun adapter è un operatore
interattivo: li chiama in sequenza lo script
[build_real_road.py](../../scripts/build_real_road.py).

## 7.1 Nomi degli oggetti: chi è fisica e chi è solo grafica

Assetto Corsa decide il comportamento di una mesh dal suo nome. La regola è implementata in
[surfaces.py:17](../../src/ac_track_exporter/track/surfaces.py): un nome che comincia con
cifre seguite da una chiave (`1ROAD_main` → `ROAD`) è una mesh fisica; tutto il resto è
solo grafica.

| Prefisso / nome | Tipo | Chi lo crea |
|---|---|---|
| `1ROAD_main` | fisica, superficie `ROAD` | `geo/road_builder.py` |

La carreggiata non è più un nastro di un quad ogni 2 m: in curva quel quad non è piano (le
due sezioni non sono parallele) e la sua diagonale piegava l'asfalto, che nei tornanti
stretti (raggio 5–9 m) dava colpi secchi alle ruote. `_road_surface` in
[road_builder.py](../../src/ac_track_exporter/geo/road_builder.py) divide ogni sezione in 4
colonne e, dove la sezione ruota, in sotto-sezioni finché il bordo si sposta di al massimo
0,25 m. Bordi, quote delle sezioni e sezione piatta restano identici. Misura sulle linee
delle ruote a 80 km/h: picco da 1,56 g a 0,78 g, torsione massima da 1,25 a 0,41 %/m.
| `1VERGE_L`, `2VERGE_R` | fisica, superficie `VERGE` (banchina 0,6 m) | road_builder, rinominate in [build_real_road.py:378](../../scripts/build_real_road.py) |
| `3GRASS_terrain` | fisica, superficie `GRASS` | [build_real_road.py:238](../../scripts/build_real_road.py) + `terrain_adapter` |
| `1WALL_proxy` | collisione invisibile (`WALL`) | `collision_adapter` |
| `CONTEXT_*` | grafica: case, tetti, muri OSM, vigneti | `context_adapter` |
| `SCENERY_*` | grafica: vegetazione, arredo, recinzioni, orizzonte, evento | tutti gli altri adapter |

Regola d'oro del progetto: **le mesh visive non hanno mai fisica**. Le cose solide che
un'auto può raggiungere ricevono una parete invisibile semplificata (§7.10).

## 7.2 Ordine di costruzione

L'ordine conta: ogni adapter usa come ostacolo ciò che è già stato costruito (le
recinzioni evitano le case, l'arredo evita le recinzioni, l'erba evita tutto, le collisioni
leggono tutto). La prima fase lavora su una descrizione astratta della scena
(`SceneSpec`); poi `build_scene` crea gli oggetti Blender e gli adapter successivi
lavorano direttamente sulla scena.

| # | Passo | Chiamata | Fase |
|---|---|---|---|
| 1 | Terreno cucito alle banchine | `stitch_ground` – [build_real_road.py:239](../../scripts/build_real_road.py) | SceneSpec |
| 2 | Case, muri, vigneti da OSM (se esiste `context-features.json`) | `open_context` – [build_real_road.py:253](../../scripts/build_real_road.py) | SceneSpec |
| 3 | Vegetazione "leggera" iniziale, paletti segnavia | `light_scenery` – [build_real_road.py:257](../../scripts/build_real_road.py) | SceneSpec |
| 4 | Segnaletica orizzontale | `build_markings` – [build_real_road.py:266](../../scripts/build_real_road.py) | SceneSpec |
| 5 | Texture di superficie (procedurali, poi CC0 se presenti) | [build_real_road.py:278-307](../../scripts/build_real_road.py) | SceneSpec |
| 6 | Trattori, pali della luce, cartelli, cipressi | `add_distant_props` – [build_real_road.py:310](../../scripts/build_real_road.py) | SceneSpec |
| 7 | Creazione della scena Blender | `build_scene` – [build_real_road.py:319](../../scripts/build_real_road.py) | Blender |
| 8 | Alpha collegato per `mat_vine` e `mat_tree_cutout_*` | [build_real_road.py:322-328](../../scripts/build_real_road.py) | Blender |
| 9 | Varianti di asfalto e prato, rappezzi | `vary_surfaces` – [build_real_road.py:333](../../scripts/build_real_road.py) | Blender |
| 10 | Boschi e campi di sfondo | `green_backdrop` – [build_real_road.py:334](../../scripts/build_real_road.py) | Blender |
| 11 | Guardrail rilevati | `place_guardrails` – [build_real_road.py:335](../../scripts/build_real_road.py) | Blender |
| 12 | Muri a secco | `drystone_walls` – [build_real_road.py:338](../../scripts/build_real_road.py) | Blender |
| 13 | Portali di partenza/arrivo, Bar Sport | `build_event` – [build_real_road.py:339](../../scripts/build_real_road.py) | Blender |
| 14 | Rifinitura del tratto campione 0–520 m | `refine_sample_section` – [build_real_road.py:343](../../scripts/build_real_road.py) | Blender |
| 15 | Recinzioni e moduli di confine | `place_fences` – [build_real_road.py:374](../../scripts/build_real_road.py) | Blender |
| 16 | Arredo stradale, luci, evento, sponsor (restituisce le sorgenti `night`) | `place_furniture` – [build_real_road.py:375](../../scripts/build_real_road.py) | Blender |
| 17 | Vegetazione a impostor (alberi, ulivi, boschetti, siepi, erba) | `impostor_vegetation` – [build_real_road.py:382](../../scripts/build_real_road.py) | Blender |
| 17b | Piedi delle carte vegetali sotto il terreno | `ground_card_feet` – [build_real_road.py:396](../../scripts/build_real_road.py) | Blender |
| 18 | Gonna d'orizzonte | `horizon_skirt` – [build_real_road.py:365](../../scripts/build_real_road.py) | Blender |
| 19 | Collisioni invisibili | `collision_proxies` – [build_real_road.py:369](../../scripts/build_real_road.py) | Blender |
| 20 | Smooth shading, materiali alpha-test, nodi proxy nascosti, `surfaces.ini`, `ext_config.ini` | [build_real_road.py:372-428](../../scripts/build_real_road.py) | export |

Osservazione: `drystone_walls` (passo 12) lascia un varco dove trova `SCENERY_START_`,
`SCENERY_FINISH_` o `SCENERY_Mizzole_` ([roadside_adapter.py:132-133](../../src/ac_track_exporter/addon/roadside_adapter.py)),
ma quegli oggetti vengono creati solo al passo 13. Il controllo quindi vale solo per le
case OSM. Il muro a secco 7250–7330 m sinistra e il portale d'arrivo (~7268 m) potrebbero
sovrapporsi: **da verificare** in gioco.

## 7.3 Convenzioni comuni a tutti gli adapter

- **Stazione**: metri planimetrici lungo la linea d'asse dalla partenza (0 m) all'arrivo
  (7368,5 m sui 3701 campioni). La classe `Route` di
  [fence_adapter.py:89](../../src/ac_track_exporter/addon/fence_adapter.py), riusata da
  `furniture_adapter`, converte una stazione in punto, tangente, normale sinistra e
  larghezza interpolata.
- **Lato**: `+1` = sinistra, `-1` = destra rispetto al senso di marcia Mizzole → Castagnè.
- **Distanza dal bordo** (`gap`): misurata dal bordo della carreggiata **modellata**, cioè
  con la larghezza stimata ×1,5 ([build_real_road.py:145](../../scripts/build_real_road.py)),
  non dal bordo reale.
- **Quota**: ogni oggetto si appoggia al suolo con un raggio verticale (`BVHTree.ray_cast`)
  sul terreno, sulle banchine o sulla strada.
- **Strada più vicina**: `RoadIndex.nearest` ([build_real_road.py:51](../../scripts/build_real_road.py))
  restituisce distanza, quota e indice del campione più vicino. Serve a non posare nulla su
  un altro tratto della stessa strada, cosa frequente ai tornanti.
- **Casualità ripetibile**: ogni adapter ha il proprio generatore con seme fisso (per
  esempio `20261205` in [vegetation_adapter.py:150](../../src/ac_track_exporter/addon/vegetation_adapter.py)),
  quindi due build uguali danno la stessa scena. Gruppi aggiunti dopo hanno un seme proprio
  (`20261206` boschetti, `20261207` siepi), così non spostano le piante già esistenti.
- **Carte incrociate (X cards)**: una pianta è fatta di due quadrati verticali incrociati, a
  doppia faccia, con texture ritagliata: 8 triangoli per pianta
  ([impostors.py:87](../../src/ac_track_exporter/addon/impostors.py)).

## 7.4 Terreno e superfici visive

### terrain_adapter

[terrain_adapter.py:11](../../src/ac_track_exporter/addon/terrain_adapter.py) taglia dalla
griglia del terreno (celle di 20 m con il DTM di sfondo, 1 km oltre il tracciato) un
corridoio esattamente uguale al bordo esterno delle due banchine, poi ritriangola con
`delaunay_2d_cdt`. Terreno, banchine e asfalto condividono gli stessi vertici: niente
fessure, niente "gonne". Alle due testate della strada il bordo viene spezzato negli stessi
punti di asfalto e banchina, per evitare giunzioni a T che lasciano trasparire il cielo
([terrain_adapter.py:26-31](../../src/ac_track_exporter/addon/terrain_adapter.py)). UV
planari ogni 16 m. Nella build attuale: 65.011 vertici e 121.644 triangoli.

### surface_adapter

`vary_surfaces` ([surface_adapter.py:35](../../src/ac_track_exporter/addon/surface_adapter.py))
aggiunge varianti di materiale **senza toccare la geometria fisica**:

| Materiale | Dove | Origine |
|---|---|---|
| `mat_road_village` | 0–150 m e 3050–4950 m (borghi, Via Bisano) | `road_village.png` |
| `mat_road_weathered` | 2260–3050 m | `road_provincial.png` schiarita |
| `mat_road_resurfaced` | 6400–6790 m e rappezzi | `road_provincial.png` scurita |
| `mat_road_provincial` | resto (SP35, Via della Torre) | `road_provincial.png` |
| `mat_grass_dry` / `mat_grass_uplands` | prato secco dove `broad > 0,75`; alture sopra 265 m (+22·`broad`) relativi alla partenza | tinte del prato |

Le zone sono in [surface_adapter.py:67-74](../../src/ac_track_exporter/addon/surface_adapter.py)
e vengono assegnate con `zone(face.index*2)`: si presume una faccia d'asfalto ogni 2 m,
approssimazione valida solo con il passo di campionamento di 2 m. I **rappezzi**
(`SCENERY_asphalt_repairs`, 190 quadrati) sono strisce 11 mm sopra l'asfalto, più frequenti
nei tratti di paese ([surface_adapter.py:92-115](../../src/ac_track_exporter/addon/surface_adapter.py)).

La funzione `tinted` dello stesso file produce copie tinte di un'immagine con numpy; la
usano anche `meadow_ground` e lo sfondo.

### Prato e banchina (`meadow_ground`)

Alla fine della passata di vegetazione,
[vegetation_adapter.py:534](../../src/ac_track_exporter/addon/vegetation_adapter.py)
assegna `meadow_large.png` (16 m) a tutti i materiali di prato, ciascuno con ripetizione e
rotazione proprie perché le ripetizioni delle zone vicine non si allineino:
`mat_grass` 16 m / 23°, `mat_grass_dry` 18,5 m / 61°, `mat_grass_uplands` 21 m / −17°,
`mat_backdrop_meadow` 40 m / 9° ([vegetation_adapter.py:547-549](../../src/ac_track_exporter/addon/vegetation_adapter.py)).
Le banchine ricevono il nuovo materiale `mat_verge` con `verge_strip.png`: ghiaia sul
bordo dell'asfalto che sfuma in erba, 8 m per ripetizione.

### Texture generate durante la build

[surface_textures.py:11](../../src/ac_track_exporter/track/surface_textures.py) genera
texture 512 px originali (rumore a più scale) per `road`, `grass`, `stone`, `roof`,
`facade`, `bark`, `leaves`. Le facciate hanno finestre con scuri (una ripetizione = 6 m,
due piani). Asfalto e prato vengono poi sostituiti dalle texture di `assets/surfaces/` se
presenti ([build_real_road.py:283-298](../../scripts/build_real_road.py)).

## 7.5 Contesto edificato (context_adapter)

[context_adapter.py:21](../../src/ac_track_exporter/addon/context_adapter.py) legge
`context-features.json` (estratto OSM fuori dal repository) e costruisce:

- **edifici** entro 150 m dalla strada: pareti estruse dall'impronta, altezza dal tipo OSM
  (`hut` 2,6 m, `detached` 5,6 m, `church` 8,5 m…) o da `building:levels` × 3 m; tetto a
  padiglione o a capanna. Le case entro 62 m dalla strada prendono a rotazione dieci
  palette (`avorio`, `sabbia`, `ocra`, `rosa_antico`…, [context_adapter.py:38-49](../../src/ac_track_exporter/addon/context_adapter.py)),
  ognuna un materiale `mat_<palette>`. Gli edifici che invadono la carreggiata (+0,45 m)
  vengono omessi (47 nella build attuale);
- **muri** OSM (`barrier=wall/retaining_wall/fence/hedge`): parallelepipedi spessi 24 cm,
  alti 0,6 m (muro) o 1,1 m; `CONTEXT_walls` (`mat_stone`) e `CONTEXT_concrete`;
- **vigneti** (`landuse=vineyard` entro 420 m): filari ogni 4 m (7 m oltre 155 m) fatti di
  nastri ritagliati alti 1,6 m con la texture originale `vine.png`
  ([vine_texture.py:8](../../src/ac_track_exporter/track/vine_texture.py)) → `CONTEXT_vines`;
- la **chiesa di Castagnè** con campanile, orologio e portale (texture originali).

Restituisce anche i rettangoli degli edifici (+4 m), che `light_scenery` usa per non
piantare alberi dentro le case.

## 7.6 Vegetazione

La vegetazione è stratificata: una prima passata semplice, poi una sostituzione completa
con impostor CC0 e infine gruppi mirati dove Street View mostrava qualcosa.

### Prima passata (scenery_adapter, tree_cutouts)

`light_scenery` ([scenery_adapter.py:57](../../src/ac_track_exporter/addon/scenery_adapter.py))
pianta ogni 8 campioni alberi a chiome sferiche (`SCENERY_trees` + `SCENERY_trunks`) a
12–65 m dalla strada e cespugli sferici a 5–22 m, paletti segnavia bianchi e neri ogni 24
campioni (`SCENERY_posts`, `SCENERY_bands`, 291 nella build), ciuffi di sottobosco
(`SCENERY_low_undergrowth`) e alberi a sagoma (`SCENERY_billboard_trees_0..2`) con le
texture originali di [tree_cutouts.py:8](../../src/ac_track_exporter/track/tree_cutouts.py).
Questi alberi e cespugli sferici sono **provvisori**: la passata a impostor li sostituisce.

### Tratto campione 0–520 m (sample_section)

[sample_section.py:154](../../src/ac_track_exporter/addon/sample_section.py) rifinisce il
primo mezzo chilometro dalle note di [sample-section-0-500.md](../references/sample-section-0-500.md):
rimuove le chiome sferiche e costruisce, con texture originali di
[sample_textures.py](../../src/ac_track_exporter/track/sample_textures.py), muro in sasso a
destra e muro intonacato a sinistra nel paese (40–112 m), parapetti del ponticello
(118–134 m) con corrimano d'acciaio, recinzione a paletti con due fili, alberi ripariali,
bordo di bosco continuo a sinistra della SP35, frutteto e filari di vigna a destra, pali
della luce in legno con tre cavi (`SCENERY_sample_*`). Le posizioni sono indicative, non
rilevate.

### Passata a impostor (vegetation_adapter + impostors)

[vegetation_adapter.py:143](../../src/ac_track_exporter/addon/vegetation_adapter.py) è il
cuore della vegetazione. Usa gli impostor di `assets/vegetation/`: rendering ortografici di
modelli Poly Haven CC0 con alpha 0/255. Le regole, in ordine:

1. **Sostituzione delle chiome sferiche**: ogni tronco diventa un albero a carte della
   stessa altezza; nelle zone `OLIVES` (1150–1950 e 2700–3450 m) l'80% diventa ulivo
   largo 4,2–5,8 m. Ogni cespuglio sferico diventa un arbusto a carte.
2. **Fasce boscate** `WOODLAND` ([vegetation_adapter.py:45-46](../../src/ac_track_exporter/addon/vegetation_adapter.py)):
   arbusti a 1,6–3 m dal bordo ogni 2,2–3,4 m, poi tre file di latifoglie a 6, 11 e 17 m,
   alte 8–18 m.
3. **Uliveti in filari** `GROVES` ([vegetation_adapter.py:41-43](../../src/ac_track_exporter/addon/vegetation_adapter.py)):
   appezzamenti di 95–140 m di strada, sesto 6,5 × 5,5 m, da 5,5 m fino a 16–34 m dal
   bordo; il 22% degli appezzamenti resta prato, il 5% delle piante manca. Niente ulivi
   nelle celle di 8 m occupate da vigneti. L'impostor `olive_1` (inclinato dal vento) è
   scelto una volta su sette.
4. **Boschetti** (`COPSE_*`, [vegetation_adapter.py:50-52](../../src/ac_track_exporter/addon/vegetation_adapter.py)):
   ogni 80–150 m per lato, gruppi di raggio 7–16 m a 24–115 m dal bordo, alberi più alti
   al centro, arbusti sul margine. Build attuale: 75 boschetti, 503 alberi.
5. **Siepi** sui prati vuoti (`HEDGE_*`, [vegetation_adapter.py:54-57](../../src/ac_track_exporter/addon/vegetation_adapter.py)):
   ogni 4 m si sonda il terreno a 7, 12, 18 e 25 m dal bordo; se per almeno 40 m tre sonde
   su quattro trovano prato libero, nasce una siepe sinuosa a 9–18 m, con un albero ogni
   ~14 arbusti, varchi casuali (cancelli) e qualche pianta isolata davanti. Build attuale:
   28 siepi, 2.248 m.
6. **Erba alta in banchina**: un nastro per lato a ~0,75 m dal bordo, alto ~0,8 m, con
   interruzioni di 4–20 m (sfalci); dietro, erbacce e fiori sparsi. Il nastro si
   interrompe davanti a muri, case, guardrail, recinzioni e arredo (`SOLID_PREFIXES`,
   [vegetation_adapter.py:30-33](../../src/ac_track_exporter/addon/vegetation_adapter.py)).
7. Gli alberi a sagoma della prima passata e i boschi di sfondo ricevono le immagini
   impostor (`swap_image` su `mat_tree_cutout_0..2`).

Oggetti creati: `SCENERY_impostor_trees_0..2`, `SCENERY_impostor_trees_olive_0..2`,
`SCENERY_impostor_bushes`, `SCENERY_impostor_verge`. Materiali: `mat_cutout_tree_0..2`,
`mat_cutout_tree_olive_0..2`, `mat_cutout_bushes`, `mat_cutout_verge`. La regione UV di
ogni pianta è in [impostors.py:19-22](../../src/ac_track_exporter/addon/impostors.py)
(`FULL`, quattro arbusti `BUSHES` nell'atlante 2×2, `GRASS_STRIP`, quattro `WEEDS`).

**Piedi a terra.** Una carta incrociata è piantata in piano alla quota del suo centro: sui
pendii il bordo a valle restava sospeso e mostrava il taglio dell'immagine (radici "di
cartone"). Come ultimo passo della vegetazione `build_real_road.py` chiama
`ground_card_feet` ([impostors.py](../../src/ac_track_exporter/addon/impostors.py)): per ogni
carta dei materiali in `GROUNDED_MATERIALS` (alberi, ulivi, arbusti, erba di banchina; non
recinzioni né muri) i due angoli bassi scendono 15 cm sotto il terreno trovato con un raggio
verticale. Gli angoli si muovono solo verso il basso e la cima resta dov'era. Mizzole:
42.578 carte, 36.693 angoli abbassati, nessuna carta più sospesa (prima era sospeso ~27 %
degli angoli degli ulivi, fino a 2 m). Nel log: `Card feet: {...}`.

![Recinzioni, rete parapalloni e vegetazione a 5240 m](img/recinzioni-5240m.jpg)

### Boschi e campi di sfondo (backdrop_adapter)

[backdrop_adapter.py:11](../../src/ac_track_exporter/addon/backdrop_adapter.py) riempie la
valle lontana. Ogni 43 campioni, per lato, prova macchie di bosco a 110, 260, 470 e 740 m
(raggio 34–78 m): 480 macchie nella build. Le facce del terreno oltre 48 m dalla strada
prendono quattro materiali 128 px generati al volo (`mat_backdrop_woodland`,
`mat_backdrop_meadow`, `mat_backdrop_field_light`, `mat_backdrop_field_dark`), questi ultimi
due con righe di coltura orientate per appezzamento lungo una griglia diagonale di 95 × 77
m. Nelle macchie: un albero a carte ogni ~200 m², più alti al centro, oltre 68 m dalla
strada e fuori dai vigneti (`SCENERY_valley_woodland_0..2`, 13.260 alberi).

## 7.7 Manufatti a bordo strada

### Guardrail (roadside_adapter.place_guardrails)

[roadside_adapter.py:17](../../src/ac_track_exporter/addon/roadside_adapter.py) unisce il
rilievo di base `guardrails.json` della cartella sorgente (fuori dal repository, 1 tratto)
con [mizzole-guardrails-streetview.json](../../assets/mizzole-guardrails-streetview.json)
(15 tratti). Per ogni tratto copia, in moduli da ~2 m, la sagoma indicata in `profile`
presa dalla libreria `moduli-bordo-strada.blend` della cartella sorgente; il guardrail
segue la strada a `larghezza/2 + 0,92 m` dal centro ([roadside_adapter.py:39](../../src/ac_track_exporter/addon/roadside_adapter.py))
e il terreno vertice per vertice. Materiale `mat_guardrail_steel` (texture 4×4 grigio
acciaio), oggetti `SCENERY_surveyed_guardrail_<n>`. Build: 16 tratti, 658 moduli. Formato
dei file nel capitolo [11](11-file-di-rilievo.md).

### Muri a secco (roadside_adapter.drystone_walls)

I cinque muri sono scritti nel codice, nella tupla `DRYSTONE_WALLS`
([roadside_adapter.py:98-104](../../src/ac_track_exporter/addon/roadside_adapter.py)):
`(inizio, fine, lato, altezza, distanza dal bordo)`.

| m | Lato | Altezza | Distanza |
|---|---|---|---|
| 1298–1360 | dx | 1,8 m | 0,7 m |
| 1650–1760 | sx | 0,9 m | 3,5 m |
| 3095–3290 | sx | 1,4 m | 0,4 m |
| 4870–4960 | dx | 1,0 m | 1,2 m |
| 7250–7330 | sx | 1,15 m | 0,5 m |

Ogni muro è un nastro spesso 0,5 m (`DRYSTONE_THICKNESS_M`) con faccia verso la strada,
cresta, faccia posteriore e testate, affondato 35 cm nel terreno, con altezza che ondeggia
del ±5%. Texture `drystone_wall.png` (2 m per ripetizione), materiale `mat_drystone_wall`,
oggetti `SCENERY_drystone_wall_<n>`; 816 quadrati nella build.

### Recinzioni (fence_adapter)

[fence_adapter.py:138](../../src/ac_track_exporter/addon/fence_adapter.py) legge
[mizzole-fences-streetview.json](../../assets/mizzole-fences-streetview.json) (35 tratti). I
tipi sono in `FENCE_TYPES` ([fence_adapter.py:36-42](../../src/ac_track_exporter/addon/fence_adapter.py)):

| Tipo | Texture | Altezza disegnata | Note |
|---|---|---|---|
| `mesh_green` | `fence_mesh_green.png` | 1,5 m | rete romboidale; la texture si ripete in verticale se più alta (rete parapalloni da 6 m) |
| `panel_green` | `fence_panel_green.png` | 1,5 m | pannelli elettrosaldati, ripetibile in verticale |
| `bars_iron` | `fence_bars_iron.png` | 1,2 m | ringhiera a sbarre con punte; scalata, non ripetuta |
| `wood_rail` | `fence_wood.png` (metà alta) | 1,1 m | staccionata a due traverse |
| `wood_wire` | `fence_wood.png` (metà bassa) | 1,25 m | paletti con tre fili |

Come viene posata: il tratto è diviso in campate di ~2,5 m (`SPAN_M`); a ogni palo si
calcola il punto a `gap_m` oltre il bordo, si trova la quota con un raggio sul suolo e si
scarta il palo se cade troppo vicino a un altro tratto di strada (tornanti) o entro 0,6 m
da una casa o da una struttura dell'evento ([fence_adapter.py:158-162](../../src/ac_track_exporter/addon/fence_adapter.py)).
Una campata con un palo scartato non viene disegnata (2 nella build). Ogni campata è una
sola carta a doppia faccia (4 triangoli), affondata 6 cm; dove la recinzione finisce si
aggiunge una sottile striscia di palo di chiusura. Con `base_m` sotto la recinzione nasce un
muretto in cemento spesso 25 cm (`SCENERY_fence_base`, `mat_concrete`); `lift_m` alza la
recinzione, per esempio sopra un muro a secco.

Oggetti `SCENERY_fence_<tipo>` e `SCENERY_fence_base`; materiali
`mat_cutout_fence_mesh_green`, `mat_cutout_fence_panel_green`, `mat_cutout_fence_bars_iron`,
`mat_cutout_fence_wood`, con soglia alpha 0,3 (più bassa degli alberi, per non perdere i
fili sottili). Build: 2.462,8 m, 987 campate, 4.854 triangoli.

![Ringhiera a sbarre su muretto a Pian di Castagnè, 4860 m](img/ringhiera-4860m.jpg)

### Moduli di confine sui prati aperti (boundary_modules)

Dove la banchina dava su un prato vuoto, la strada sembrava tagliata nel nulla.
[boundary_modules.py](../../src/ac_track_exporter/track/boundary_modules.py) definisce dieci
moduli di confine; ogni riga di
[mizzole-boundaries.json](../../assets/mizzole-boundaries.json) nomina un modulo, un tratto
e un lato, e `expand` la trasforma in normali righe di recinzione che `fence_adapter`
disegna con lo stesso codice (carte che seguono il terreno, muretti di un materiale a
scelta con `base_material`, paracarri in pietra).

| Modulo | Contesto | Parti |
|---|---|---|
| `muro_edera` | case | muro in pietra 1,2 m + edera (morbida) |
| `muretto_cancellata` | case | muretto intonacato 0,6 m + ringhiera `bars_iron` |
| `aiuola` | case | cordolo 0,15 m + due file di fiori (tutto morbido) |
| `siepe_lauro` | case | due file di lauro potato, 1,6 m |
| `vigneto_pali` | vigneti | pali in cemento con quattro fili, 1,8 m |
| `rete_pali_legno` | frutteti, uliveti | pali di castagno e rete quadra, 1,2 m |
| `muretto_secco_lavanda` | uliveti | muro a secco 0,6 m + lavanda (morbida) |
| `staccionata_croce` | campagna | staccionata con croci di Sant'Andrea, 1,1 m |
| `siepe_spontanea` | campagna | due file di rovi e sambuco (morbide) |
| `paracarri_catena` | campagna | paracarri in pietra 0,7 m + catena (morbida) |

Il file si genera una volta con [plan_boundaries.py](../../scripts/plan_boundaries.py) e poi
si ritocca a mano. I 20 tratti di prato aperto (nessuna recinzione, muro, siepe, vigna,
guardrail o albero entro 8 m dal bordo per almeno 40 m) sono stati misurati sulla scena
costruita e classificati con il `landuse` OSM (vigneto, frutteto) e la distanza dalla casa
più vicina (≤ 25 m: case). Nessuna parte sta a meno di 1,2 m dal bordo (`MIN_EDGE_M`,
errore se violato); all'esterno delle curve (più di 15° in 40 m) il modulo si sposta di 1 m
in più. Mizzole: 71 righe, ~2,5 km (113 righe di recinzione dopo `expand`).

Le parti morbide (edera, fiori, lavanda, rovi, catena, cordolo delle aiuole) diventano
`SCENERY_boundary_soft_*` e non hanno collisione; muri, ringhiere, lauro, pali e
staccionate restano `SCENERY_fence_*` / `SCENERY_fence_base_<materiale>` e ricevono la
parete `1WALL_proxy` come le recinzioni. Le nove texture nuove (`fence_ivy`,
`fence_flowers`, `fence_laurel`, `fence_bramble`, `fence_lavender`, `fence_vineyard_posts`,
`fence_wire_square`, `fence_cross`, `fence_chain`) sono originali, generate da
[make_roadside_textures.py](../../scripts/make_roadside_textures.py); i materiali
vegetali e di legno sono in `ROUGH_MATERIALS` del file CSP.

### Arredo stradale (furniture_adapter, props_atlas)

[furniture_adapter.py:161](../../src/ac_track_exporter/addon/furniture_adapter.py) legge
[mizzole-furniture-streetview.json](../../assets/mizzole-furniture-streetview.json) (190
righe) e costruisce scatole e prismi low-poly, tutti mappati su un unico atlante
`roadside_props.png` 512 px. Le regioni dell'atlante (cartelli di località, specchio,
capitello, cassonetto, ecc.) e 16 campioni di colore piatto sono in
[props_atlas.py:11-34](../../src/ac_track_exporter/track/props_atlas.py).

| Oggetto | Contenuto | Collisione |
|---|---|---|
| `SCENERY_props_heavy` | cassonetti, campane del vetro, armadi tecnici, capitello, bidoni col fuoco | pareti `1WALL` entro 9 m |
| `SCENERY_pole_lamps` | pali dei lampioni (8 m) | paletti ottagonali entro 7 m |
| `SCENERY_props_light` | cartelli, pali, bidoni, panchine, specchio, teste dei lampioni, paletti delle lucette e degli sponsor | nessuna |
| `SCENERY_props_chevrons` | delineatori di curva 60 × 60 cm | nessuna |
| `SCENERY_props_led_red`, `SCENERY_props_led_green` | lenti delle lucette degli organizzatori (materiali `mat_led_red`, `mat_led_green`) | nessuna |
| `SCENERY_props_fire_glow` | braci nei bidoni dei tifosi (`mat_fire_glow`) | nessuna |
| `SCENERY_props_sponsor_<variante>` | cartelloni degli sponsor (`mat_sponsor_<variante>`) | nessuna |

Tipi legati all'evento e alla notte:

- `lamp`: palo di 8 m, braccio verso la strada lungo `variant` metri (0,7 se vuoto), testa a
  ~7,8 m. 79 lampioni (7 visti su Street View, 72 aggiunti per la notte), al massimo ~110 m
  l'uno dall'altro;
- `led`: lucetta degli organizzatori su un paletto da 1 m, lente di 10 cm; `variant` `red`
  (all'esterno della curva, lampeggia) o `green` (all'interno, fissa). 12 lucette in 6 curve
  pericolose;
- `fire_barrel`: fusto da 200 l aperto con le braci 10 cm sotto il bordo. 10 bidoni
  all'interno delle curve dove stanno i tifosi;
- `flare`: fumogeno acceso da un tifoso; `variant` `red`, `pink`, `yellow`, `green` o `blue`.
  **Non disegna mesh**: segna solo il punto dove CSP disegna fumo e luce (§7.12). 12 fumogeni
  accanto ai bidoni e all'arrivo;
- `sponsor`: `md_banner` (Carrozzeria Autofficina Revisioni MD) e `sempre_se` (Gruppo
  Sempre Se' Mizzole) sono striscioni 2,6 × 1,3 m legati a due paletti di legno, bordo basso
  a 0,35 m, lungo la banchina e girati di 25° verso chi arriva; `md_logo` è un cartello
  quadrato di 0,9 m su un palo di 2,35 m. Ogni variante ha il suo materiale con la texture
  di [assets/sponsors/](../../assets/sponsors/README.md); il retro usa il colore del bordo
  della stampa. 16 cartelloni a partenza, arrivo e vicino ai tifosi, all'interno delle curve.

Per lampioni, lucette, bidoni e fumogeni `place_furniture` restituisce anche la lista
`night`: dove è finita la sorgente di luce (sotto la testa del lampione, sulla lente, sopra
il bidone, all'altezza della mano), così le luci CSP coincidono con le mesh anche quando la
riga viene spostata per evitare un ostacolo.

Regole di posa: il punto è a `gap_m` (default 1,5 m) oltre il bordo; se è troppo vicino a
un'altra strada (meno di 0,3 m oltre il suo bordo) o tocca un ostacolo (case, muri, muri a
secco, recinzioni, strutture dell'evento: `OBSTACLES`, [furniture_adapter.py:38-40](../../src/ac_track_exporter/addon/furniture_adapter.py))
si riprova 0,8 e 1,6 m più in là; se fallisce ancora, la riga viene saltata e annotata
nelle statistiche (`skipped`). I cartelli guardano chi arriva: il loro orientamento punta
dal punto della strada 20 m prima; i pannelli stanno 5 cm davanti ai pali. Il cartello di
pericolo "curva" e le frecce dei delineatori si specchiano da soli secondo il verso della
curva nei 40 m successivi (`turn_at`). I delineatori usano il materiale
`mat_curve_chevron` creato da `add_distant_props`: se quel materiale manca, restano solo i
paletti. Build del 6 dicembre 2026, prima di sponsor e fumogeni: 162 elementi, nessuno
saltato, 9 spostati, 4.564 triangoli (con 74 elementi erano 1.744).

![Cartello di località CASTAGNÈ](img/cartello-castagne.jpg)

### Oggetti sparsi (roadside_adapter.add_distant_props)

[roadside_adapter.py:209](../../src/ac_track_exporter/addon/roadside_adapter.py) aggiunge
due trattori rossi nei campi, cinque pali con cavi intorno a 1,9–2,1 km, tre cartelli
(due delineatori bianchi su nero e un cartello rettangolare) e due cipressi a ~6,5 km.
Le posizioni sono **indici di campione** scritti nel codice (vedi §7.14). Materiali piatti
`mat_tractor_red`, `mat_rubber`, `mat_pole`, `mat_wire`, `mat_cypress`,
`mat_curve_chevron`.

### Evento di partenza e arrivo (event_adapter)

[event_adapter.py:14](../../src/ac_track_exporter/addon/event_adapter.py) costruisce, con
materiali originali, i portali `SCENERY_START_*` e `SCENERY_FINISH_*` esattamente sui
traguardi `AC_AB_START` (60 m) e `AC_AB_FINISH` (100 m prima della fine): pilastri, striscione
alto 5,15 m, scacchiera a terra, transenne bianche e rosse, semaforo e freccia alla
partenza. A Mizzole aggiunge il fronte del "Bar Sport" con insegna, un muretto con
staccionata e un albero d'ombra (`SCENERY_Mizzole_*`).

## 7.8 Segnaletica orizzontale (road_markings)

[road_markings.py:132](../../src/ac_track_exporter/track/road_markings.py) costruisce un
solo oggetto `SCENERY_road_markings` dal file
[mizzole-markings-streetview.json](../../assets/mizzole-markings-streetview.json):

- mezzeria `dash` (4,5 m di vernice, 7,5 m di vuoto), `short_dash` (3 / 4,5 m), `solid`,
  `double` (due linee a ±11 cm) ([road_markings.py:24-26](../../src/ac_track_exporter/track/road_markings.py));
- bordi `solid` o `dash` (1,5 / 1,5 m) 15 cm dentro il bordo;
- strisce pedonali: bande da 50 cm ogni metro su tutta la larghezza. Mezzeria e bordi si
  fermano 1 m prima e dopo, grazie alla lista `holes` e a `open_spans`
  ([road_markings.py:60-74](../../src/ac_track_exporter/track/road_markings.py));
- bande trasversali di rallentamento.

Le linee sono quadrati piatti 8 mm sopra l'asfalto, spezzati a ogni campione per seguire le
curve, con UV lungo la linea ogni 4 m. Il materiale è `mat_road_paint` con
`road_paint.png` se esiste, altrimenti `mat_post_white`
([build_real_road.py:268-276](../../scripts/build_real_road.py)). Build: 3.270 m di
mezzeria, 10.256 m di bordi, 2 attraversamenti, 5 bande.

![Strisce pedonali a 1122 m: la mezzeria si interrompe](img/strisce-1122m.jpg)

## 7.9 Orizzonte (horizon_adapter)

[horizon_adapter.py:54](../../src/ac_track_exporter/addon/horizon_adapter.py) costruisce
`SCENERY_horizon`, sei anelli intorno al rettangolo del terreno (fattori di scala da 1 a
2,55, `SCALES`), che usano il DTM di sfondo dove c'è e altrimenti un profilo regionale
approssimato: pianura dell'Adige a sud (~45 m), Lessini a nord (~650 m). L'ultimo anello è
una cresta di chiusura sempre più alta del punto più alto della strada + 1,5 m di occhio +
22 m (`CLOSING_MARGIN_M`), per non lasciare cielo sotto l'orizzonte; arriva a ~11 km,
dentro il piano lontano di 15 km di CSP in VR. 2.109 triangoli, materiale
`mat_backdrop_woodland`. È uno skyline, non un rilievo.

## 7.10 Collisioni invisibili (collision_adapter)

Politica decisa in [0015-grip-and-collisions.md](../decisions/0015-grip-and-collisions.md),
implementata in [collision_adapter.py:45](../../src/ac_track_exporter/addon/collision_adapter.py):

- **pareti**: per gli oggetti in `LINEAR` (guardrail, muri a secco, muri del tratto
  campione, muri OSM, chiesa, transenne, recinzioni, arredo pesante) e le facciate delle
  case, ogni vertice entro `REACH_M` = 9 m dal bordo viene proiettato sulla strada e
  raccolto in stazioni da 2 m per famiglia e lato. Ogni catena di stazioni consecutive
  diventa una parete verticale a doppia faccia sulla distanza più vicina alla strada, da
  0,5 m sotto il piede fino alla cima dell'oggetto (almeno 1 m; per le case 3,5 m). Nulla
  dentro la carreggiata (striscioni, archi);
- **paletti**: tronchi, pali, pilastri e cipressi (`POSTS`) entro 7 m diventano prismi
  ottagonali di raggio 0,3 m (0,15 m i pilastri) e alti 3 m. Niente collisione per
  alberelli sotto 2,5 m, arbusti, erba, vigne.

Tutto finisce in un'unica mesh `1WALL_proxy`. È invisibile due volte: nodo KN5
`renderable` e ombre disattivati da `hide_proxies`
([collision_adapter.py:193](../../src/ac_track_exporter/addon/collision_adapter.py)) e
materiale `mat_cutout_invisible`, completamente trasparente con alpha test. Il doppio
sistema esiste perché in gioco i proxy erano comparsi come sagome scure. Build: 2.281
stazioni di parete, 587 paletti, 19.084 triangoli (la decisione 0015 ne stimava ~8.000,
prima di recinzioni e arredo).

## 7.11 Superfici fisiche e grip

`WALL` non va in `surfaces.ini` ([surfaces.py:94-95](../../src/ac_track_exporter/track/surfaces.py)).
Le altre tre superfici del tracciato vengono da `DEFAULT_SURFACES`
([surfaces.py:63](../../src/ac_track_exporter/track/surfaces.py)) e dalle definizioni
personalizzate di [build_real_road.py:403-408](../../scripts/build_real_road.py). Il file
generato `data/surfaces.ini` contiene:

| Chiave | Mesh | FRICTION | DAMPING | Valida per il giro | Suono / FFB | DIRT_ADDITIVE | Vibrazione (gain / length) |
|---|---|---|---|---|---|---|---|
| `ROAD` | `1ROAD_main` | 0,98 | 0 | sì | — / NULL | 0 | 0 / 0 |
| `VERGE` | `1VERGE_L`, `2VERGE_R` | 0,88 | 0 | sì | grass.wav / GRASS | 0,15 | 0,12 / 0,4 |
| `GRASS` | `3GRASS_terrain` | 0,74 | 0 | no | grass.wav / GRASS | 0,4 | 0,25 / 0,5 |

Il passaggio asfalto → banchina → prato è graduale (0,98 → 0,88 → 0,74) e l'erba non ha
damping: confrontata con le piste Kunos installate, la resistenza all'avanzamento si usa
solo per ghiaia e sabbia. Tutte le texture e varianti visive (prato secco, alture, campi di
sfondo) restano sulla stessa mesh `3GRASS_terrain`, quindi hanno lo stesso grip. Valori
iniziali, da tarare in gioco.

## 7.12 Configurazione CSP

Il file [mizzole-csp.ini](../../assets/mizzole-csp.ini) diventa
`extension/ext_config.ini` del pacchetto, ma solo se lo slug è `actx_mizzole_castagne`
([build_real_road.py:412-428](../../scripts/build_real_road.py)); la build aggiunge in
coda le luci notturne e aggiorna l'hash nel manifest.

| Sezione | Contenuto |
|---|---|
| `[GRASS_FX]` | erba 3D di CSP su `mat_grass`, `mat_grass_dry`, `mat_grass_uplands`, `mat_sample_meadow`, `mat_backdrop_meadow`; l'erba non cresce sotto asfalti, facciate e `mat_stone` (`OCCLUDING_MATERIALS`) |
| `[RAIN_FX]` | `PUDDLES_MATERIALS` vuoto: le pozzanghere riflettevano il cielo e sembravano buchi nell'asfalto. `SOAKING_MATERIALS`: asfalti, vernice, prati, banchina, sfondo, tetti, muri. `ROUGH_MATERIALS`: ogni superficie naturale, alberi, arbusti, vigna, cipressi e staccionata, perché sotto la pioggia non diventino lucidi |
| `[MATERIAL_ADJUSTMENT_0]` | asfalti con `ksSpecular` 0,045 e `ksSpecularEXP` 18 |
| `[LIGHT_POLLUTION]` | bagliore del cielo di Verona (centro città a ~7 km a ovest e ~5 km a sud dell'origine), letto da Sol per il cielo notturno |
| `[CONDITION_0..2]` | `ACTX_MIZZOLE_TWILIGHT` (altezza del sole, LUT 83° → 94°, dove 90° è l'orizzonte), `ACTX_MIZZOLE_LED_BLINK` (stessa curva, lampeggio 0,8 Hz), `ACTX_MIZZOLE_FLAME` (sempre attiva, tremolio) |
| `[LIGHT_n]` | due luci fisse sui portali di partenza e arrivo, poi una per ogni lampione (79, portata 40 m, `SPOT` 140, colore caldo) e una per ogni lucetta LED (12, rossa o verde, portata 8 m) |
| `[MATERIAL_ADJUSTMENT_1..3]` | `ksEmissive` acceso di notte su `mat_led_red` (lampeggia), `mat_led_green` e sulle braci `mat_fire_glow` (tremola) |
| `[INCLUDE: common/particles_track.ini]` | modelli di particelle di CSP |
| `[ACTX_FIRE_k : Particles_Bonfire]` | un fuoco per ogni bidone dei tifosi (10): fiamma, fumo, scintille e luce tremolante di ~10 m, sempre acceso |
| `[ACTX_FLARE_k : Particles_Flare]` | un fumogeno per ogni riga `flare` (12) con `Position` e `Color`: fumo colorato, scintille, luce tremolante di 12 m, giorno e notte |

Le sezioni dopo `[MATERIAL_ADJUSTMENT_0]` sono generate da
[mizzole_lighting.py](../../src/ac_track_exporter/track/mizzole_lighting.py) (`night_config`)
con le posizioni restituite da `place_furniture` (§7.7): ogni luce sta sulla sua mesh. Solo
se il file d'arredo non ha lampioni la build ricade sulle otto luci fisse di prima, a 5,7 m
d'altezza nei due borghi (`_GANTRIES` + `_LIGHTS`).

**Quando si accendono.** La condizione segue l'angolo del sole dallo zenit: spente fino a
83° (sole 7° sopra l'orizzonte), al 25 % a 88°, piene a 94° (sole 4° sotto), con un
ritardo (`LAG`) per non lampeggiare. Orari calcolati per Mizzole (accensione → piena / piena
fino a → spegnimento):

| Data | Sera | Mattina |
|---|---|---|
| 6 dicembre | 15:37 → 16:54 | 07:20 → 08:37 |
| 21 marzo | 17:45 → 18:48 | 06:00 → 07:02 |
| 21 giugno | 20:16 → 21:31 | 05:05 → 06:20 |
| 21 settembre | 18:31 → 19:34 | 06:44 → 07:47 |

Bidoni e fumogeni non dipendono dal sole: bruciano sempre. **Luna**: Sol segue la data vera
grazie ai `geotags` di `ui_track.json` (cap. 9); il 6 dicembre 2026 è una falce calante al
7 % che la sera non è ancora sorta, la luna piena cade tra il 22 e il 24 dicembre 2026.
**Fari delle auto**: nulla nel tracciato li disattiva; si accendono con il tasto L.

Se si aggiunge o rinomina un materiale, va aggiunto a mano qui: i nomi non vengono
controllati dalla build.

## 7.13 Texture: originali, procedurali, CC0

| Gruppo | Origine | Script |
|---|---|---|
| Recinzioni, moduli di confine e atlante dell'arredo (`assets/props/`) | originali, disegnate con numpy da forme semplici | [make_roadside_textures.py](../../scripts/make_roadside_textures.py) |
| Cartelloni degli sponsor (`assets/sponsors/`) | scritte e loghi degli sponsor dell'evento, marchi dei titolari, **esclusi dalla licenza del progetto** ([README](../../assets/sponsors/README.md)) | [make_sponsor_textures.py](../../scripts/make_sponsor_textures.py) |
| Asfalti, prato grande, banchina, muro a secco (`assets/surfaces/`) | derivate da foto **CC0 Poly Haven** (`asphalt_04`, `worn_asphalt`, `road_damaged`, `sparse_grass`, `gravel_ground_01`, `stacked_stone_wall`) e dal prato di `meadow_tile.png` | [prepare_surface_textures.py](../../scripts/prepare_surface_textures.py) |
| `road_paint.png` | procedurale (rumore), stesso script | idem |
| Impostor di piante (`assets/vegetation/`) | render di modelli **CC0 Poly Haven** (`tree_small_02`, `shrub_01`, `shrub_02`, `grass_medium_01`, `island_tree_02`, `island_tree_03`) | [bake_vegetation_impostors.py](../../scripts/bake_vegetation_impostors.py) |
| `grass-natural-*.png` | immagine originale generata il 4 dicembre 2026 con uno strumento di generazione immagini (prompt in `assets/surfaces/README.md`) | — |
| Generate in build (nessun file) | procedurali: `surface_textures`, `sample_textures`, `tree_cutouts`, `vine_texture`, tinte 64 px di `_texture`, sfondo 128 px, orologio, `event_red`, `guardrail_steel`, `invisible` | moduli `track/` e adapter |

I sorgenti CC0 stanno fuori dal repository (`track-sources/textures/polyhaven/`,
`track-sources/vegetation/polyhaven/`). Nessuna immagine Street View è inclusa.

### Elenco completo di `assets/`

| File | Byte | Pixel | Ruolo |
|---|---|---|---|
| `mizzole-csp.ini` | 1.850 | — | modello di `ext_config.ini` (§7.12) |
| `mizzole-fences-streetview.json` | 6.478 | — | rilievo recinzioni, 35 righe |
| `mizzole-furniture-streetview.json` | — | — | rilievo arredo più luci, lucette, bidoni, fumogeni e sponsor, 190 righe |
| `mizzole-boundaries.json` | — | — | moduli di confine sui prati aperti, 71 righe |
| `props/fence_ivy.png`, `fence_flowers.png`, `fence_laurel.png`, `fence_bramble.png`, `fence_lavender.png`, `fence_vineyard_posts.png`, `fence_wire_square.png`, `fence_cross.png`, `fence_chain.png` | 628.632–928.071 | 1024×512 | moduli di confine, alpha (vedi `props/README.md`) |
| `sponsors/README.md` | — | — | origine e uso dei loghi degli sponsor |
| `sponsors/sponsor_md_banner.png`, `sponsor_sempre_se.png` | 162.510 / 337.686 | 1024×512 | striscioni 2:1 |
| `sponsors/sponsor_md_logo.png` | 107.938 | 512×512 | cartello quadrato |
| `mizzole-guardrails-streetview.json` | 2.888 | — | rilievo guardrail, 15 righe |
| `mizzole-markings-streetview.json` | 1.851 | — | rilievo segnaletica |
| `props/README.md` | 1.045 | — | descrizione texture di recinzioni e arredo |
| `props/fence_mesh_green.png` | 1.078.554 | 1024×512 | rete romboidale, 2,5 × 1,5 m, alpha |
| `props/fence_panel_green.png` | 763.183 | 1024×512 | pannello elettrosaldato, alpha |
| `props/fence_bars_iron.png` | 859.356 | 1024×512 | ringhiera a sbarre, 2,5 × 1,2 m, alpha |
| `props/fence_wood.png` | 884.167 | 1024×512 | staccionata (metà alta) e paletti con fili (metà bassa) |
| `props/roadside_props.png` | 154.812 | 512×512 | atlante opaco dell'arredo |
| `surfaces/README.md` | 2.889 | — | fonti, licenze, prompt del prato |
| `surfaces/road_provincial.png` | 3.204.196 | 1024×2048 | asfalto SP35 / Via della Torre, carreggiata × 16 m |
| `surfaces/road_village.png` | 2.953.005 | 1024×2048 | asfalto dei borghi e di Via Bisano |
| `surfaces/meadow_large.png` | 8.745.341 | 2048×2048 | prato, 16 × 16 m |
| `surfaces/verge_strip.png` | 251.101 | 128×1024 | banchina 0,6 × 8 m, ghiaia → erba |
| `surfaces/drystone_wall.png` | 1.665.399 | 1024×1024 | muro a secco, 2 × 2 m |
| `surfaces/road_paint.png` | 18.667 | 64×512 | vernice consumata della segnaletica |
| `surfaces/grass-natural-v1.png` | 2.263.558 | 1024×1024 | prato originale di prima generazione (vedi nota) |
| `surfaces/grass-natural-source-v1.png` | 4.431.002 | 1254×1254 | sorgente della precedente, non usata dalla build |
| `vegetation/README.md` | 1.507 | — | fonti e ricostruzione degli impostor |
| `vegetation/tree_broadleaf_0..2.png` | 188.073 / 203.208 / 182.762 | 512×512 | latifoglia da tre azimut |
| `vegetation/olive_0..2.png` | 254.440 / 241.827 / 144.625 | 512×512 | ulivi (1: inclinato) |
| `vegetation/bushes_atlas.png` | 362.447 | 512×512 | quattro arbusti, 2×2 |
| `vegetation/verge_atlas.png` | 169.623 | 512×512 | erba alta (metà alta), quattro erbacce (metà bassa) |
| `vegetation/meadow_tile.png` | 609.211 | 512×512 | prato visto dall'alto, 4 m; base di `meadow_large` e `verge_strip` |

La cartella `vegetation/_raw/` contiene 30 render intermedi **non usati dalla build**
(totale 4.420.452 byte): `bush_0..3.png` e `bush_0..3_f.png` (77–123 kB), `grass.png` (189.795),
`grass_f.png` (122.687), `meadow.png` (584.046), `olive_0..2.png` e `olive_0..2_f.png`
(138–329 kB), `shrub_02_a..d_LOD0.png` e varianti `_f` (19–49 kB), `tree_0..2.png`
(275–302 kB), `weeds.png` (82.602), `weeds_f.png` (47.104).

Nota: la build carica `grass-natural-v1.png` come `grass.png`
([build_real_road.py:283-285](../../scripts/build_real_road.py)), ma più avanti
`meadow_ground` sostituisce l'immagine di `mat_grass` e delle sue varianti con
`meadow_large.png`. È probabile che `grass-natural-v1.png` non sia più visibile nel KN5
finale: **da verificare**.

## 7.14 Budget di prestazioni

Il tracciato si guida in VR, quindi ogni oggetto fuori strada deve costare poco. Numeri
della build attuale (`build-summary.local.json`): **472.140 triangoli**, 1.040.583
vertici, KN5 da 98,2 MB.

| Famiglia | Triangoli (circa) |
|---|---|
| Terreno cucito | 121.644 |
| Boschi di sfondo (13.260 alberi × 8) | ~106.000 (calcolato) |
| Passata a impostor (alberi, ulivi, siepi, erba) | 59.768 |
| Collisioni invisibili | 19.084 |
| Tratto campione (aggiunti / tolti) | +8.740 / −13.536 |
| Recinzioni | 4.854 |
| Orizzonte | 2.109 |
| Arredo stradale | 1.744 |

Scelte che tengono basso il conto:

- **Carte incrociate invece di modelli**: un albero costa 8 triangoli, una campata di
  recinzione 4. I materiali ritagliati (`mat_cutout_*`, `mat_tree_cutout_*`, `mat_vine`)
  vengono esportati come `ksPerPixelAT` con alpha-to-coverage, `ksAlphaRef` 0,45 per le
  piante e 0,3 per le recinzioni ([build_real_road.py:391-397](../../scripts/build_real_road.py)).
  Gli impostor hanno alpha 0/255 e il colore delle foglie sotto i texel trasparenti, così
  le mipmap non fanno aloni scuri.
- **Poche texture condivise**: un atlante 512 px per tutto l'arredo; 128 px per lo sfondo.
- **Collisione semplificata**: una mesh sola di proxy invece della fisica sulle mesh
  visive.
- **Divisione automatica** delle mesh oltre 65.536 vertici (4 avvisi in build: boschi di
  sfondo e `CONTEXT_vines`).

Punti aperti: le texture sono PNG (in DDS sarebbero più leggere da caricare); FPS in VR con
recinzioni e arredo ancora **da verificare** in gioco
([2026-12-04-surfaces-olives-walls.md](../test-reports/2026-12-04-surfaces-olives-walls.md)).
Per i controlli di qualità vedi [10-verifica-e-qualita.md](10-verifica-e-qualita.md).

## 7.15 Valori scritti nel codice specifici di Mizzole

Per riusare gli adapter su un'altra strada (vedi
[06-replicare-un-altro-tracciato.md](06-replicare-un-altro-tracciato.md)) questi valori
vanno spostati in file di progetto o riscritti. Attenzione: alcuni sono in **metri**, altri
in **indici di campione** (un campione ≈ 2 m).

| Valore | Dove | Unità |
|---|---|---|
| Nomi dei file `assets/mizzole-*-streetview.json` | [build_real_road.py:264](../../scripts/build_real_road.py), [fence_adapter.py:46](../../src/ac_track_exporter/addon/fence_adapter.py), [furniture_adapter.py:44](../../src/ac_track_exporter/addon/furniture_adapter.py), [roadside_adapter.py:23](../../src/ac_track_exporter/addon/roadside_adapter.py) | — |
| CSP solo per lo slug `actx_mizzole_castagne`, file `mizzole-csp.ini` | [build_real_road.py:412-421](../../scripts/build_real_road.py) | — |
| Larghezza 2,8 m a 3100–4890 m (Via Bisano) | [build_real_road.py:138-139](../../scripts/build_real_road.py) | m |
| Griglia di partenza 34 m, box 31 m, traguardo 60 m, arrivo 100 m prima della fine | [build_real_road.py:156, 165, 185](../../scripts/build_real_road.py) | m |
| Zone d'asfalto 150 / 2260 / 3050 / 4950 / 6400 / 6790 m | [surface_adapter.py:67-74](../../src/ac_track_exporter/addon/surface_adapter.py) | m (via `face.index*2`) |
| Soglia alture 265 m sopra la partenza | [surface_adapter.py:86](../../src/ac_track_exporter/addon/surface_adapter.py) | m |
| `OLIVES`, `GROVES`, `WOODLAND` | [vegetation_adapter.py:37-46](../../src/ac_track_exporter/addon/vegetation_adapter.py) | m |
| `DRYSTONE_WALLS` | [roadside_adapter.py:98-104](../../src/ac_track_exporter/addon/roadside_adapter.py) | m |
| Trattori (995, 1980), pali (951–1045), cartelli (755, 764, 2759), cipressi (3280, 3285) | [roadside_adapter.py:237, 258, 289, 313](../../src/ac_track_exporter/addon/roadside_adapter.py) | indici |
| Alberi più fitti oltre l'indice 2450, uliveto basso 850–1600, sagome escluse 1660–2450, sagome da 1220 | [scenery_adapter.py:120, 127, 208-209](../../src/ac_track_exporter/addon/scenery_adapter.py) | indici |
| Chiesa OSM id 141959185 e facciata su Piazza Marconi (coordinate) | [context_adapter.py:129-159](../../src/ac_track_exporter/addon/context_adapter.py) | — |
| Muri OSM alti 2 m in cemento tra 3425 e 3560 | [context_adapter.py:222](../../src/ac_track_exporter/addon/context_adapter.py) | indici (≈ 6850–7120 m) |
| Zone del tratto campione (`SECTION_M`, `VILLAGE`, `BRIDGE`, `LANE_END`, `ORCHARD_END`), alberi ripariali | [sample_section.py:29-35, 383-385](../../src/ac_track_exporter/addon/sample_section.py) | m |
| Bar Sport, cortile, albero d'ombra rispetto al campione 1 | [event_adapter.py:61-98](../../src/ac_track_exporter/addon/event_adapter.py) | m |
| Profilo regionale (pianura 45 m, colline 650 m a nord), cresta +22 m | [horizon_adapter.py:28, 63-69](../../src/ac_track_exporter/addon/horizon_adapter.py) | m s.l.m. |
| Luci fisse `_GANTRIES` / `_LIGHTS`, curva crepuscolare, `[LIGHT_POLLUTION]` di Verona | [mizzole_lighting.py](../../src/ac_track_exporter/track/mizzole_lighting.py) | m, km |
| Tratti di prato aperto e moduli scelti | [plan_boundaries.py](../../scripts/plan_boundaries.py) (`STRETCHES`) | m |
| Varianti degli sponsor e loro texture | [furniture_adapter.py](../../src/ac_track_exporter/addon/furniture_adapter.py) (`SPONSORS`) | — |
| Varianti `castagne`, `bisano`, `mizzole_end` dei cartelli di località (e testo disegnato nell'atlante) | [furniture_adapter.py:293-294](../../src/ac_track_exporter/addon/furniture_adapter.py), [props_atlas.py:15-17](../../src/ac_track_exporter/track/props_atlas.py) | — |
| Grip di `GRASS` e `VERGE` | [build_real_road.py:403-408](../../scripts/build_real_road.py) | — |
