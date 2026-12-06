# Mizzole – Castagnè via Bisano: tracciato pronto per Assetto Corsa

Questa cartella contiene il tracciato già costruito, pronto da installare, e il progetto
Blender da cui è stato esportato. Non serve Python né Blender per giocarlo.

| File | Contenuto | Dimensione |
|---|---|---|
| `actx_mizzole_castagne.zip` | il tracciato: una cartella `actx_mizzole_castagne/` da mettere in `content/tracks` | ~67 MB |
| `blender/actx_mizzole_castagne.blend.zip` | il progetto Blender (texture incluse) e la linea centrale `mizzole_castagne.centerline.json` | ~57 MB |
| `SHA256SUMS.txt` | impronte SHA-256 dei due zip | |

Strada da punto a punto (A → B) di circa 7,4 km sulle colline a est di Verona: Mizzole,
la SP35, Via Bisano, Pian di Castagnè, Via della Torre, Castagnè.

## Requisiti

- **Assetto Corsa** per PC (Steam). Non è un tracciato per Assetto Corsa Competizione.
- **Custom Shaders Patch** (CSP) consigliata: il file `extension/ext_config.ini` regola
  erba (GrassFX), pioggia (RainFX) e luci. Provato con CSP 0.2.7 e il meteo Sol, anche in
  VR. Senza CSP il tracciato si carica, ma senza quegli effetti.
- Content Manager è comodo ma non indispensabile.

## Installazione

**Con Content Manager**: trascina `actx_mizzole_castagne.zip` sulla finestra di Content
Manager e conferma l'installazione.

**A mano**:

1. Apri lo zip ed estrai la cartella `actx_mizzole_castagne` dentro
   `<cartella di Assetto Corsa>\content\tracks\`. Su Steam di solito è
   `...\steamapps\common\assettocorsa\content\tracks\`.
2. Controlla che il percorso finale sia
   `content\tracks\actx_mizzole_castagne\actx_mizzole_castagne.kn5`
   (non `actx_mizzole_castagne\actx_mizzole_castagne\...`).
3. Avvia il gioco: il tracciato compare come **"Mizzole - Castagne via Bisano"**.

Se avevi già una versione precedente, sostituisci tutta la cartella (non mescolare i file).

## Come guidarla

- Modalità: Pratica o Hotlap. È un percorso da A a B con una sola piazzola di partenza
  (`pitboxes: 1`); il tempo parte alla via di Mizzole e si ferma all'arrivo di Castagnè
  (helper `AC_AB_START`/`AC_AB_FINISH`, come nelle cronoscalate pubblicate come mod).
  L'Hotlap parte dalla griglia (`AC_HOTLAP_START_0`).
- Non ci sono linee per l'IA (`ai/fast_lane.ai`): niente avversari controllati dal
  computer.
- Partenza a Mizzole, arrivo a Castagnè; dopo il traguardo c'è uno spazio per rallentare.
- Di notte (con CSP) 79 lampioni si accendono al crepuscolo secondo l'altezza del sole; nelle
  curve pericolose ci sono lucette degli organizzatori (rossa all'esterno, verde
  all'interno), bidoni col fuoco e fumogeni dei tifosi. Sole e luna seguono la data scelta
  grazie ai `geotags` di `ui_track.json`. I fari dell'auto si accendono con il tasto L.

## Controllare l'integrità dei file

In PowerShell, dalla cartella `release`:

```powershell
Get-FileHash .\actx_mizzole_castagne.zip -Algorithm SHA256
```

Il valore deve coincidere con la riga corrispondente di `SHA256SUMS.txt`.

## Il progetto Blender

`blender/actx_mizzole_castagne.blend.zip` contiene il file `.blend` prodotto dalla build
(Blender 4.5 LTS), con tutte le texture incorporate (62): si apre su qualsiasi PC senza
altri file. Il `.blend` è un **risultato** della build (`scripts/build_real_road.py`): le
modifiche fatte a mano si perdono quando si ricostruisce. Come usarlo, modificarlo e
riesportarlo: [docs/manuale/08-progetto-blender.md](../docs/manuale/08-progetto-blender.md).

## Attribuzioni e licenze

Il tracciato è costruito con dati aperti e con texture originali o CC0:

- geometria della strada e contesto: © OpenStreetMap contributors, licenza ODbL 1.0
  (https://www.openstreetmap.org/copyright);
- quote del terreno: Regione del Veneto, DTM LiDAR 5 m e DTM 25 m (vedi
  [ATTRIBUZIONI.md](../ATTRIBUZIONI.md) per il testo esatto e le licenze);
- modelli e foto di partenza per vegetazione e asfalto: Poly Haven, CC0 1.0;
- i loghi sui cartelloni (Carrozzeria Autofficina Revisioni MD, Gruppo Sempre Se'
  Mizzole) sono marchi dei rispettivi titolari, sponsor dell'evento, esclusi dalla licenza
  del progetto: non si possono riusare.

Le immagini di Google Street View sono state usate solo come riferimento visivo per
decidere dove mettere recinzioni, cartelli e guardrail: nessuna immagine è inclusa.
Elenco completo: [ATTRIBUZIONI.md](../ATTRIBUZIONI.md) e
[docs/manuale/04-dati-e-fonti.md](../docs/manuale/04-dati-e-fonti.md).

"Assetto Corsa" è un marchio dei rispettivi titolari; questo progetto non è affiliato a
Kunos Simulazioni.

## Problemi noti

- Larghezze della strada stimate dalle classi regionali, non misurate.
- Anteprima (`ui/preview.png`) da un render; contorno e mappa sono disegnati dalla
  carreggiata. `data/map.ini` allinea la mappa al tracciato: allineamento e cronometraggio
  A→B sono da confermare in gioco.
- Prova in gioco fatta dall'autore in VR; FPS e collisioni dipendono dalla configurazione.

Ricostruire il tracciato da zero: [docs/manuale/05-costruire-il-tracciato.md](../docs/manuale/05-costruire-il-tracciato.md).
