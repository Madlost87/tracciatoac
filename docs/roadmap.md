# Roadmap

Regola: **nessuna milestone successiva prima che M1 sia verificata in gioco.**

## M0 — Specifiche e proof of concept (questa fase) ✅
- Ricerca su fonti e licenze, specifica del KN5, ADR, architettura.
- Writer v5 puro, reader diagnostico, validatore, builder del pacchetto, installazione sicura.
- Add-on con tre operatori; export headless; scena demo originale; test unit/golden/Blender.

## M1 — MVP verificato in gioco ⏳
1. Eseguire la checklist di [testing-strategy.md](testing-strategy.md) §6 su Windows con AC.
2. Correggere le convenzioni smentite (orientamento degli helper, UV, winding, `lodOut`).
3. Registrare l'esito in `docs/test-reports/`.
4. Provare l'add-on su Blender 4.2 LTS e 4.5 LTS su Windows.
5. Primo confronto con un KN5 prodotto da ksEditor (§5).

## M-GEO — Strade reali (in corso, parallelo a M1)
1. ✅ OSM → linea centrale in metri locali → strada piatta con banchine, barriere e helper.
2. ⬜ **DTM**: lettura di griglie ESRI ASCII (`.asc`) e GeoTIFF non compressi, campionamento bilineare
   lungo l'asse in UTM, levigatura del profilo longitudinale con pendenza massima, terreno ai lati (fascia
   di 50–150 m) dal DTM.
3. ⬜ Pendenza trasversale e sopraelevazione; larghezza variabile.
4. ⬜ Import GPX come asse alternativo o di correzione.
5. ⬜ Helper per percorsi punto-punto, dopo la verifica in gioco.
6. ⬜ Oggetti a lato strada (guard rail realistici, muretti) da tag OSM (`barrier=*`) o a mano.

## M2 — Qualità del contenuto
- Conversione DDS con mipmap (BC1/BC3/BC7), vedi [ADR 0005](decisions/0005-textures-and-dds.md).
- Mesh fisiche separate e invisibili (`isRenderable`/`isVisible`).
- Flag per nodo (castShadows, transparent, lodIn/lodOut, layer) da proprietà dell'oggetto o JSON con wildcard.
- Proprietà dei materiali da UI, più shader comuni per circuiti (`ksPerPixelAT`, `ksPerPixelMultiMap`, `ksTree`, …) con validazione dei campi.
- `data/map.ini` coerente con `map.png`, una volta verificato il formato.
- Controlli in più: spawn sopra ROAD/PIT, gate a cavallo della strada.

## M3 — Circuiti reali
- Preservazione della gerarchia (nodi dummy con matrici locali).
- Più KN5 con `models.ini`; layout multipli `models_<layout>.ini` + `ui/<layout>/`.
- Writer in streaming per scene grandi, con numpy opzionale per accelerare l'adapter.
- Avvio di AC o Content Manager dal pulsante Install/Test (solo con conferma).
- Report di validazione esportabile (JSON) per la CI dei progetti di circuiti.

## M4 — AI e oltre
- Specifica del formato `.ai` con lo stesso rigore del KN5.
- Generazione di una `fast_lane.ai` approssimata dalla centerline (da valutare).
- Scrittura v6, se il campo `extra` viene compreso e se offre vantaggi.
- Integrazioni CSP (`ext_config.ini`) solo dove documentate pubblicamente.
