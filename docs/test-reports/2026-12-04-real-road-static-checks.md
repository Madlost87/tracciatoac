# Mizzole–Castagnè: controlli del modello e installazione

Data: 4 dicembre 2026. Windows, Blender 4.5.9 LTS, anteprime Cycles CUDA su GTX 1070.
Questa è una verifica offline: non certifica guida, FPS o cronometraggio in Assetto Corsa.

## Esiti

- 179 test passati, compresa integrazione Blender. Ruff pulito, mypy pulito su 42 moduli.
- Esportazione: 333.036 triangoli; zero errori di validazione. Quattro avvisi:
  suddivisione di terreno, alberi e cespugli nel limite KN5; assenza di muri fisici continui.
- Raccordo: 7.402 punti dei bordi; zero punti senza corrispondenza, scarto massimo
  0,315 mm; primi 500 m 0,310 mm. Nessuno scarto strada–banchina.
- Pit e griglia sulla carreggiata, altezza helper 0,4 m. Orientamenti concordi
  con la tangente crescente del percorso, allineamento circa 1. Nessuna inversione
  degli assi: Blender X est/Y nord; AC X est/Z sud.
- Comparsa a circa 33/35 m, START a circa 61 m, FINISH a circa 7.270 m di ascissa
  planimetrica; circa 98 m di strada residua. Portali allineati ai helper.
- Escluse 26 sezioni di contorno in conflitto con la fascia stradale. Nessuna
  copertura edilizia sopra centro e due corsie campionate lungo tutto il percorso.
- Ispezionate cinque anteprime: generale, guida, partenza dal punto di comparsa,
  arrivo e via Bisano. START e freccia leggibili davanti al pilota.
- Anteprima del menu sostituita con un render della scena. Manifest aggiornato.
- Installazione completata e sei file verificati con SHA-256 nel gioco.
  Backup: ac_backups/actx_mizzole_castagne-20261204-110813.

## Limiti emersi

Edifici e vegetazione sono ancora schematici e ripetitivi. La nuova texture del
terreno è un'immagine originale generata; non una fotografia del luogo. È un
miglioramento tecnico del prototipo, non una finitura al livello della reference.
Il semaforo è statico. La linea AI manca, la minimappa non è calibrata con map.ini,
il comportamento del cronometraggio A–B e della sessione non è verificato.
Le pendenze brevi fino a +21%/-25% richiedono guida e riscontro, così come le
larghezze stimate e le protezioni laterali. Non sono stati verificati tutti gli
incroci o gli oggetti con una prova fisica nel gioco. L'audit edilizio non è un
controllo esaustivo di collisioni. Le barriere decorative non bloccano le auto.

## Passo successivo per la qualità visiva

Rifinire un tratto campione di 300–500 m con vegetazione dall'aspetto naturale,
materiali e bordi stradali più credibili, fabbricati meno ripetitivi e dettagli
riconoscibili. Valutare quel tratto con le impostazioni grafiche abituali
dell'utente, prima di estendere la finitura all'intero percorso.
