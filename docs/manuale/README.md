# Manuale del progetto Mizzole – Castagnè via Bisano

Questo manuale racconta tutto il progetto: che cosa è stato costruito, con quali dati e
strumenti, come è organizzato il codice, come si ricostruisce il tracciato da zero e come
si usa lo stesso metodo per un'altra strada.

![Curva verso Castagnè, render dal KN5](img/curva-castagne.jpg)

## Capitoli

| # | Capitolo | Di cosa parla |
|---|---|---|
| 1 | [Panoramica](01-panoramica.md) | cos'è il progetto, il percorso, i numeri, lo stato, chi ha fatto cosa |
| 2 | [Storia e metodo](02-storia-e-metodo.md) | cronologia dal 3 al 5 dicembre 2026, rilievo su Street View, prove in VR, bug importanti |
| 3 | [Architettura](03-architettura.md) | moduli Python, flusso dei dati, ordine della build, decisioni di progetto |
| 4 | [Dati e fonti](04-dati-e-fonti.md) | da dove viene ogni dato, licenze, cosa è nel repository e cosa no |
| 5 | [Costruire il tracciato](05-costruire-il-tracciato.md) | da un PC Windows pulito al tracciato installato in Assetto Corsa |
| 6 | [Replicare un altro tracciato](06-replicare-un-altro-tracciato.md) | guida passo passo e lista di tutto ciò che è specifico di Mizzole |
| 7 | [Scenografia](07-scenografia.md) | terreno, superfici, vegetazione, muri, guardrail, recinzioni, arredo, segnaletica, collisioni, CSP |
| 8 | [Progetto Blender](08-progetto-blender.md) | cosa contiene il `.blend`, come aprirlo, modificarlo e riesportarlo |
| 9 | [Formato KN5 e pacchetto AC](09-formato-kn5-e-pacchetto-ac.md) | come nasce il KN5, cartella del tracciato, Content Manager, CSP, installazione |
| 10 | [Verifica e qualità](10-verifica-e-qualita.md) | test automatici, viste ricostruite dal KN5, controlli in gioco, limiti noti |
| 11 | [File di rilievo](11-file-di-rilievo.md) | formato dei JSON di guardrail, recinzioni, arredo e segnaletica |

Attribuzioni e licenze di dati e texture: [ATTRIBUZIONI.md](../../ATTRIBUZIONI.md).

## Da dove cominciare

- **Voglio solo guidare**: [release/LEGGIMI.md](../../release/LEGGIMI.md), poi il capitolo 1.
- **Voglio ricostruire questo tracciato**: capitoli 5, 4 e 10.
- **Voglio fare un'altra strada**: capitoli 3, 4, 6, 7 e 11, in quest'ordine.
- **Voglio ritoccare il modello in Blender**: capitoli 8 e 9.
- **Voglio capire come è nato**: capitoli 1 e 2.

## Convenzioni

- I comandi sono per **Windows PowerShell 5.1** e si lanciano dalla cartella del
  repository (`<cartella-progetto>`).
- `<cartella AC>` è la cartella di installazione di Assetto Corsa, per esempio
  `...\steamapps\common\assettocorsa`.
- Le distanze lungo la strada (*stazioni*) sono in metri dalla partenza a Mizzole, misurate
  sulla linea centrale.
- I riferimenti al codice hanno la forma `file:riga`; le righe possono spostarsi con le
  modifiche successive, il nome della funzione resta il riferimento più affidabile.
- **da verificare** segna un'affermazione che non è stato possibile controllare nel codice
  o nei file; **dedotto** segna una ricostruzione da indizi indiretti.

## Altri documenti tecnici

Il manuale riassume e collega i documenti tecnici più specifici in `docs/`:
formato KN5 ([kn5-format.md](../kn5-format.md)), coordinate
([coordinate-conversion.md](../coordinate-conversion.md)), regole di validazione
([validation-rules.md](../validation-rules.md)), decisioni di progetto
([decisions/](../decisions/)), rapporti di prova ([test-reports/](../test-reports/)) e
rilievo Street View ([references/street-view-full-route.md](../references/street-view-full-route.md)).
