# 0008 — Test mediante file golden

Stato: accettato · Data: 2026-12-01

## Contesto
Serve accorgersi di qualsiasi cambiamento non voluto dei byte prodotti, senza usare file Kunos.

## Opzioni
1. Nessun golden, solo round-trip. 2. Golden da KN5 Kunos (vietato). 3. Golden generati dal progetto.

## Decisione
Opzione 3: `tests/golden/actx_demo_ring.kn5` + `summary.json`, rigenerati solo con
`scripts/update_golden.py` e annotati nel CHANGELOG. In più, test con **byte attesi costruiti a mano**
(`test_writer.py`), indipendenti dall'implementazione.

## Motivazione
I golden proteggono dalle regressioni; i byte scritti a mano proteggono dall'errore "golden
rigenerato da un writer già sbagliato".

## Conseguenze
- Un golden aggiornato è una modifica di formato e va revisionata come tale.
- Possibili differenze di hash tra piattaforme (rischio T12): il test strutturale resta il riferimento.

## Questioni aperte
- Aggiungere un golden per ogni caso limite (multi-materiale, split, specchiatura) quando saranno verificati in gioco.
