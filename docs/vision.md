# Visione

Un modder costruisce un circuito in Blender e, senza aprire ksEditor, ottiene una
cartella installabile in `assettocorsa/content/tracks` che il gioco carica.
Le operazioni sono tre: **Validate Track**, **Export KN5**, **Install/Test**.

```text
Scena Blender
  → validazione (geometria, materiali, oggetti AC)
  → normalizzazione (copia valutata e triangolata, conversione degli assi)
  → scrittura diretta del KN5
  → file complementari (surfaces.ini, ui_track.json, immagini)
  → installazione in content/tracks (con conferma e backup)
  → test in Assetto Corsa / Content Manager
```

## Principi

1. **Verificabile**: ogni campo binario ha una fonte e un livello di certezza
   ([kn5-format.md](kn5-format.md)); ogni affermazione di compatibilità ha un test registrato.
2. **Onesto sui limiti**: ciò che non è stato provato in gioco è segnalato come tale.
   Il round-trip strutturale non equivale alla compatibilità col gioco.
3. **Non distruttivo**: la scena dell'utente non viene mai modificata; l'installazione
   non sovrascrive mai contenuti altrui.
4. **Pulito legalmente**: nessun asset o codice Kunos; nessuna decifratura; codice
   di terzi solo dopo averne verificato la licenza ([licensing.md](licensing.md)).
5. **Testabile senza Blender e senza il gioco** per tutto ciò che lo consente:
   writer, validatore e builder sono Python puro.
6. **Piccoli passi**: MVP ristretto, verificato in gioco prima di estenderlo.

## Fuori ambito (per ora)

Auto, Assetto Corsa Competizione, mesh skinned e animazioni, generazione della linea AI,
cifratura/decifratura, estensioni CSP (`ext_config.ini`), LOD complessi, layout multipli.
Vedi [roadmap.md](roadmap.md).
