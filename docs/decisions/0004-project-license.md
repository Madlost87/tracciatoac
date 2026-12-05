# 0004 — Licenza del progetto: GPL-3.0-or-later

Stato: accettato · Data: 2026-12-01

## Contesto
L'add-on gira in Blender (GPL-2.0-or-later). La fonte più vicina e riutilizzabile, moppius, è GPL-3.0-or-later.
Altre fonti sono MIT, Apache-2.0 e Ms-PL.

## Opzioni
1. MIT/Apache per tutto. 2. GPL-3.0-or-later per tutto. 3. Doppia licenza: core MIT, add-on GPL.

## Decisione
**GPL-3.0-or-later** per l'intero repository.

## Motivazione
- Compatibile con l'ecosistema Blender e richiesta da extensions.blender.org.
- Permette di incorporare legalmente codice di moppius/I-Rinka (GPL-3.0+), Apache-2.0 (KinG) e MIT (semiloker), se servirà.
- Una sola licenza è più semplice da gestire per i contributori.

## Conseguenze
- Il codice Ms-PL (actools) resta incompatibile: solo studio, nessuna copia.
- Chi integra il writer in software proprietario non può farlo: accettato.

## Questioni aperte
- Se nascerà interesse a usare il core in altri strumenti, si potrà valutare una licenza separata per `kn5/` (richiede il consenso dei contributori).
