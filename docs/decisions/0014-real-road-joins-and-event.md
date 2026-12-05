# 0014 — Raccordi, contesto e riferimenti della cronoscalata

Data: 2026-12-04. Stato: accettato per il prototipo.

Il semplice abbassamento del terreno descritto in ADR 0013 è superato: impediva
intrusioni ma lasciava la strada sospesa. Il nuovo terreno è triangolato con
vincoli sui bordi esterni delle banchine, usando gli stessi vertici. Il corridoio
sotto asfalto e banchine è rimosso. L'audit confronta i bordi condivisi, compresi
i primi 500 m, con tolleranza 3 mm sui dati serializzati.

Edifici, muri e vigneti provengono da impronte OSM. Sono volumi indicativi;
gli elementi che attraversano la fascia stradale vengono omessi. Alberi e
cespugli sono originali, procedurali e appoggiati sulla mesh del terreno.
Le chiome usano 80 triangoli per lobo. Non è una replica fotogrammetrica.

Texture originali a risoluzione limitata, con variazioni a più scale e UV in
metri. Le facciate usano proiezioni nel piano della singola parete; la vecchia
proiezione X/Z schiacciava le texture sulle pareti parallele all'asse Y.
I volumi edilizi rimangono a facce piane; smoothing solo su strada e vegetazione.

START e FINISH sono centrati sui rispettivi helper di cronometraggio. Portali
con luce libera nominale 4,65 m, riferimenti a scacchi a terra, barriere esterne
alla carreggiata. Semaforo statico e freccia alla partenza. Oggetti decorativi
SCENERY: non diventano barriere fisiche che possono bloccare le auto.

Il traguardo viene anticipato lungo l'ultimo tratto per conservare circa 100 m
del percorso esistente come spazio di rallentamento, anziché i precedenti 30 m.
Nessuna strada inventata oltre la piazza. Non è uno spazio di arresto certificato.

Il sistema locale conserva X est/Y nord, convertito in AC come X/Z negativo.
Pit e griglia sono spostati dopo la curva iniziale, rispettivamente a circa
31 e 34 m, perché la vecchia posizione a 10/20 m nascondeva lo START alla vista.
Lo START cronometrato è a circa 60 m, per lasciare visibile il portale davanti
all'auto senza dover guardare verso l'alto appena comparsi.
Gli helper guardano lungo la tangente crescente del percorso, localmente +Y.
L'audit controlla posizione sulla superficie, orientamento, spazio dopo l'arrivo
e copertura di edifici sopra la carreggiata. Rimangono da provare nel gioco
cronometraggio A–B, comportamento della sessione e prestazioni reali.

La texture del terreno `assets/surfaces/grass-natural-v1.png` è originale,
generata con lo strumento integrato e ridotta a 1024 px; il prompt e la sorgente
sono conservati accanto al file. Non è una fotografia o un rilievo di Mizzole.
