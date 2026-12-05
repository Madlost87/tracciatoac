# 0013 — Quote e terreno offline per il prototipo di strada reale

Stato: accettato per il prototipo · Data: 2026-12-03

## Decisione

Leggere griglie ESRI ASCII con origini corner/center e interpolazione bilineare,
anche attraverso tessere adiacenti. Nessuna estrapolazione o sostituzione silenziosa
di NoData. Il nucleo resta privo di dipendenze esterne.

La strada viene campionata sul DTM LIDAR regionale a 5 m, convertendo le coordinate
WGS84 nel Fuso 12 (meridiano 12°, k=1, falso est 3.000.000 m). Differenze fra
WGS84/GRS80 e realizzazioni geodetiche restano inferiori alla risoluzione del
rilievo ma non consentono di dichiarare precisione da rilievo stradale.
Le quote del centrolinea sono levigate con sigma 5 m; estremi conservati e
scostamento massimo registrato. Nessuna limitazione artificiale delle pendenze.

Lo sfondo usa il DTM25 regionale dove il LIDAR non copre il terreno. Una fase
separata di preparazione, con pyproj, riproietta questo solo sfondo da EPSG:3003
a EPSG:7795. Il modello stradale e l'add-on non dipendono da pyproj.
Lo sfondo è ricampionato a 20 m: il ricampionamento non aggiunge dettaglio al
rilievo originale da 25 m. Il terreno vicino alla carreggiata viene abbassato
quanto necessario per evitare intersezioni con la mesh fisica della strada.

La costruzione del prototipo è in scripts/build_real_road.py. Dati personali,
geodati scaricati e risultati restano fuori dai sorgenti condivisi.

## Larghezza

RoadOptions supporta un profilo di larghezze per campione. Per questa prima
ricostruzione le classi regionali sono convertite in valori indicativi; sui
tratti senza copertura si usa un fallback dichiarato. Non sono larghezze
misurate e vanno sostituite con rilievi o misurazioni prima di dichiarare fedeltà.

## Verifica

Test sintetici: ordine nord/sud, origini corner/center, bilineare, giunzione
fra tessere, NoData e dimensioni. Test di larghezza variabile e input errato.
Suite: 179 test passati, inclusa integrazione Blender 4.5.9 su Windows.
Lettura del KN5 e confronto geometrico su 7.402 vertici stradali: nessun punto
di terreno sopra la strada e nessuna assenza di terreno sottostante.
Questa verifica non certifica collisioni o tempi di percorrenza in gioco.

## Fonti e limiti

- Regione del Veneto, DTM LIDAR 5M, metadati r_veneto:c0101071_Lidar5m: IODL 2.0.
- Regione del Veneto, DTM25 e grafo viabilità, condizioni d'uso del Geoportale.
- OpenStreetMap contributors: ODbL 1.0 per l'asse stradale.
- Database PROJ/EPSG, conversione 6878: parametri del Fuso 12.

Piccoli ponti, larghezze puntuali, segnaletica, edifici, vegetazione, protezioni
laterali e cronometraggio punto-punto restano da verificare o modellare.
