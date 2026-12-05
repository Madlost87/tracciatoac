# Superfici senza piastrelle, ulivi, muri a secco, correzioni dalla prova in gioco

Data: 4 dicembre 2026. Windows, Blender 4.5.9 LTS. Build `build/mizzole-castagne/campione/`.
Fa seguito alla prova in gioco dell'utente (VR) di `2026-12-04-full-route-impostors.md`.
Installata in AC con backup in `ac_backups/actx_mizzole_castagne-20261204-172403`
(8 file verificati con SHA-256). Nessuna prova in gioco fatta da me.

## Segnalazioni e cause

| Segnalazione | Causa trovata | Correzione |
|---|---|---|
| Sagome strane accanto alla strada | quasi certamente le pareti e i paletti di collisione `1WALL_proxy` (materiale nero): `renderable=false` non è verificato in AC | materiale `mat_cutout_invisible`, alpha 0 con alpha test, in più al flag |
| Buchi blu all'orizzonte e sulle montagne | terreno e orizzonte chiusi (0 bordi aperti oltre al bordo esterno), ma il bordo esterno stava a 45–250 m s.l.m. contro i 442 m della cima: si vedeva il cielo sotto la linea dell'orizzonte | anello di chiusura sempre più alto del punto più alto della strada + 22 m, a ~11 km |
| Asfalto a piastrelle | UV planari ogni 3 m su una texture 1k | UV lungo la strada, texture 16 m |
| Erba a piastrelle | prato ripetuto ogni 4 m | 16 m, scala e rotazione per variante |
| Mancano gli ulivi | i 92 "ulivi" erano latifoglie tinte | impostor da modelli d'ulivo CC0, ~1.060 in filari |

## Esiti offline

- 201 test passati, 1 saltato (Blender non trovato dal test headless); mypy pulito;
  ruff: solo l'avviso preesistente B007 in `track/vine_texture.py`. Pytest usa una
  `--basetemp` nella scratchpad: la cartella temporanea di sistema non è scrivibile
  dalla sandbox.
- Esportazione: 0 errori, 4 avvisi (divisione automatica delle mesh oltre 65.536 vertici).
- Triangoli 358.092; KN5 93,8 MB (prima 75,7 MB); texture ~50 MB, PNG.
- Vegetazione: 974 ulivi in filari + 88 al posto dei vecchi alberi; 1.285 tratti di
  erba in banchina (prima 5.638), 671 piante spontanee.
- Collisioni: 794 stazioni di parete (ora anche guardrail e muri a secco) e 577
  paletti, 12.800 triangoli invisibili.
- Orizzonte: 6 anelli, 2.109 triangoli. Viste con cielo magenta da 5,2, 6,6 e 7,2 km
  (`orizzonte3-*.png`): nessun cielo sotto la linea dei rilievi.
- Anteprime Cycles `campione-v3-*.png` / `campione-v4-*.png`: asfalto continuo, muro
  del tornante in calcare grigio come su Street View, ulivi sul pendio.

## Seconda prova in gioco: "buchi azzurri" nell'ambiente

Sessione dell'utente 17:37–17:41, VR, meteo `sol_41_light_thunderstorm` (pioggia), CSP 0.2.7.
Controlli sul KN5 esportato e sulla scena:

| Controllo | Esito |
|---|---|
| Bordi aperti del suolo (strada, banchine, terreno, orizzonte) | solo il bordo esterno e le due testate della strada (giunzione a T, corretta) |
| Gradini verticali tra pezzi di suolo (stesso x,z, quota diversa > 4 mm) | 0 su 72.998 punti |
| Winding contro normali, LOD, sfere di ingombro, flag dei nodi | coerenti; LOD 0/0; nessun vertice fuori dalla sfera |
| Distanza massima della scenografia dalla strada | 10,3 km (far plane VR di CSP: 15 km) |
| Raggi dall'occhio del pilota, culling come AC, ogni 8 m, 360 direzioni, 20 elevazioni | 66 raggi su ~6,7 milioni, tutti radenti su spigoli dei pali del tratto campione e di un muro a secco; render di controllo senza cielo visibile |
| Colore sotto i texel trasparenti dei ritagli (alberi, ulivi, cespugli) | uguale al fogliame, nessun alone chiaro |
| Opacità alpha-to-coverage delle chiome per livello di mip | 0,75–0,85 da lontano: chiome un po' più rade, non buchi |
| Materiali | tutti `ksPerPixel` o `ksPerPixelAT`, nessun riflesso, nessun nodo trasparente |

Correzione: terreno chiuso anche sulle testate (0 bordi aperti oltre al bordo esterno).
Ricostruita (0 errori, 4 avvisi), test Blender e pytest verdi, installata alle 18:10 con
backup in `ac_backups/actx_mizzole_castagne-20261204-181022` (8 file verificati con SHA-256).

Ipotesi non escluse offline, da verificare con uno screenshot (F8) in gioco:
- pozzanghere RainFX: `ext_config.ini` le attivava su tutto l'asfalto e la sessione era
  sotto temporale. Riflettono il cielo e sulla strada sembrano buchi. Tolte su richiesta
  dell'utente: `PUDDLES_MATERIALS` vuoto, asfalto in `SOAKING_MATERIALS` (bagnato
  uniforme). Ricostruita e reinstallata, vedi sotto;
- foschia: dalla parte alta (km 4,8–5,5 e ~6,9) circa il 9% della vista vicino
  all'orizzonte arriva su colline a 5–10 km, che la foschia di CSP schiarisce fino al
  colore del cielo.

Senza pozzanghere: ricostruita (0 errori, 4 avvisi), installata alle 19:27 con backup in
`ac_backups/actx_mizzole_castagne-20261204-192717` (8 file verificati con SHA-256).

L'utente conferma buchi anche "nell'ambiente", non solo sulla strada. Altri controlli sul KN5:

| Controllo | Esito |
|---|---|
| Log CSP e AC della sessione | nessun errore su texture o materiali della pista (i 5 "Broken texture" arrivano dopo il caricamento delle nuvole) |
| Texel color cielo nelle 61 texture, e nei mip 1–6 delle 10 texture con alpha | 0%; il colore sotto i texel trasparenti è quello del fogliame |
| Normali (NaN, nulle, non unitarie), UV, indici | 0 su 1.040.898 vertici |
| Normali contro winding | coerenti su 358.091 facce su 358.096 (5 nelle scritte di partenza e arrivo) |

Nessuna causa geometrica. L'unica sessione con i buchi era sotto la pioggia, e nella
configurazione RainFX colline di sfondo, prati, banchine, alberi e muri non erano dichiarati
ruvidi: da bagnati CSP può renderli lucidi, e a incidenza radente riflettono il cielo. Ora
tutte le superfici naturali sono in `ROUGH_MATERIALS` (e quelle di terra anche in
`SOAKING_MATERIALS`); ogni nome è stato confrontato con i materiali del KN5. Installata alle
19:53 con backup in `ac_backups/actx_mizzole_castagne-20261204-195355` (8 file verificati).
Causa non confermata in gioco.

## Causa trovata (5 dicembre): UV sbagliate in tutto il KN5

Screenshot F8 dell'utente alla partenza, meteo `3_clear`
(`Screenshot_ks_ferrari_488_gt3_actx_mizzole_castagne_5-11-126-8-42-32.jpg`): edifici senza
finestre e con strisce diagonali, muro a secco a righe, asfalto rigato, alberi come lastre verdi
a strisce con il cielo in mezzo sul crinale. Non c'entrano né la pioggia né la foschia.

Ho rifatto la stessa inquadratura (da `AC_PIT_0`, occhio a 1,05 m, 90°) due volte: dalla scena
Blender, corretta, e con la geometria ricostruita dal KN5, che riproduce lo screenshot. Confronto
triangolo per triangolo: 0 UV uguali su 358.096. Al posto delle UV il KN5 aveva le prime due
componenti della tangente.

Causa: in `blender_adapter._mesh_source` il riferimento alla mappa UV veniva preso prima di
`calc_tangents()`, che rialloca i dati per angolo della mesh. Le UV lette dopo venivano da
memoria liberata, riempita dalle tangenti. Il difetto c'era dalla prima esportazione: spiega
anche le "sagome strane" e l'asfalto "a piastrelle" delle prove precedenti. I controlli
offline lavoravano sulla scena Blender, o sul KN5 senza texture, e non potevano vederlo.

Correzione: le UV si copiano (`foreach_get`) prima di `calc_tangents()`. Nuovo controllo nei
test Blender: le UV raccolte devono coincidere con quelle del percorso Python puro (falliva
prima della correzione).

Esiti: test Blender verdi; pytest 201 passati, 1 saltato; mypy pulito; ruff solo il B007
preesistente. Build: 0 errori, 1 avviso (prima 4: con le UV giuste si fondono più vertici e
solo `CONTEXT_vines` va ancora diviso). UV del KN5 uguali a quelle della scena su 357.556
triangoli su 358.096. I restanti sono facce sovrapposte dei guardrail, che il confronto per
posizione non separa, e le pareti di collisione invisibili. La vista della partenza
ricostruita dal KN5 coincide ora con quella di Blender.

Secondo screenshot dell'utente (08:55:05, ancora con la versione vecchia): "linee verdi"
al posto della vegetazione. Erano gli alberi ritagliati (impostor) con le UV sbagliate: ogni
sagoma mostrava una riga di texel stirata. Viste ricostruite dal KN5 nuovo dopo la partenza
(`kn5-uvfix-*.png`): filari di latifoglie, cespugli, vigneti, alberi sparsi sulle colline.

Installata il 5 dicembre alle 08:55 con backup in
`ac_backups/actx_mizzole_castagne-20261205-085537` (8 file verificati con SHA-256).
Prova in gioco ancora da fare.

## Gruppi di alberi (5 dicembre)

Su richiesta dell'utente, più alberi a gruppi, con le texture di latifoglie già presenti:

| | Prima | Dopo |
|---|---|---|
| Boschetti a 24–115 m dalla carreggiata | 0 | 88 (596 alberi, 259 cespugli al margine) |
| Alberi dei boschi di sfondo (480 macchie) | 6.079 | 13.260 |
| Triangoli totali | 358.096 | 422.384 |

KN5 83,7 MB (i 93,8 MB del 4 dicembre erano prima della correzione delle UV, che fa
fondere più vertici). Build: 0 errori, 4 avvisi (le mesh dei boschi di sfondo ora superano 65.536 vertici e
vengono divise in due nodi, come `CONTEXT_vines`). Test Blender verdi; pytest 201 passati,
1 saltato; mypy pulito; ruff solo il B007 preesistente. Viste ricostruite dal KN5 a 110,
220, 900, 1500, 2100, 2800 e 3300 campioni: gruppi di latifoglie dietro i filari e sui
crinali, colline lontane più boscose, nessuna pianta sulla strada o nei vigneti.

Installata alle 09:04 con backup in `ac_backups/actx_mizzole_castagne-20261205-090459`
(8 file verificati con SHA-256). Da verificare in gioco: aspetto e FPS in VR con ~64.000
triangoli in più.

## Recinzioni, arredo stradale e segnaletica (5 dicembre)

Su richiesta dell'utente: recinzioni di 4 tipi, una decina di tipi di arredo e le righe
bianche, tutto ricavato da un giro completo su Street View ogni 50 m
(`docs/references/street-view-full-route.md`).

| | Prima | Dopo |
|---|---|---|
| Recinzioni | solo nel tratto campione | 35 tratti, 2.463 m, 987 pannelli (4.854 triangoli) |
| Arredo stradale | 3 cartelli | 74 elementi, nessuno scartato o spostato (~1.700 triangoli) |
| Guardrail rilevati | 4 tratti | 15 tratti |
| Segnaletica | regola sul raggio di curva | rilievo: 3.270 m di mezzeria, 10.256 m di bordi, 2 attraversamenti, 5 bande |
| Siepi nei prati vuoti | 0 | 28 siepi, 2.248 m, 907 arbusti, 66 alberi |
| Boschetti | 88 gruppi, 596 alberi | 75 gruppi, 503 alberi (le siepi occupano parte dei prati) |
| Collisione | 794 stazioni di muro | 2.281 stazioni, 587 paletti, 19.084 triangoli |
| Triangoli totali | 422.384 | 472.140 |
| KN5 | 83,7 MB | 98,2 MB (texture delle recinzioni 1024 × 512) |

Controlli sulle viste ricostruite dal KN5 (inquadrature mirate sui singoli oggetti):
rete, pannelli, ringhiere su muretto, staccionata e rete parapalloni visibili e
trasparenti; cartelli rivolti verso chi arriva; frecce dei delineatori verso l'interno
della curva; doppia linea, tratteggio, strisce pedonali e bande trasversali al loro posto.
Tre difetti trovati e corretti: la mezzeria attraversava le strisce pedonali (ora le
linee si fermano 1 m prima e dopo); i pali dei cartelli stavano davanti al pannello e
coprivano lettere e pittogrammi (ora i pannelli sono 5 cm davanti ai pali); una panchina
a 7383 m, oltre la fine del percorso (7368 m), veniva scartata senza avviso (spostata a
7356 m; ora una riga fuori percorso ferma la build). Accento di CASTAGNÈ ridisegnato
come accento grave.

Build: 0 errori, gli stessi 4 avvisi di divisione delle mesh grandi. pytest 210 passati,
1 saltato (9 nuovi in `tests/unit/test_road_markings.py`); test Blender 0 errori; mypy
pulito; ruff solo il B007 preesistente.

Installata alle 10:33 con backup in `ac_backups/actx_mizzole_castagne-20261205-103356`
(8 file verificati con SHA-256). Nessuna prova in gioco fatta da me.

## Da verificare in gioco

- Recinzioni e arredo in VR: aspetto da vicino, alpha delle reti in movimento, FPS con
  ~50.000 triangoli in più.
- Che le collisioni delle recinzioni lontane (fino a 9 m) non diano urti inattesi.
- Che le sagome scure siano sparite. Se resta qualcosa, serve uno screenshot.
- La cresta di chiusura con la nebbia di CSP: dovrebbe leggersi come rilievi lontani
  velati; dalla cima verso sud non è la pianura reale fino all'orizzonte.
- FPS in VR con le texture 2k in PNG (convertirle in DDS sarebbe più leggero).
- Contatto con muri a secco e guardrail.
