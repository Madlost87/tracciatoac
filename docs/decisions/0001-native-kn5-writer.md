# 0001 — Writer KN5 nativo invece di automatizzare ksEditor

Stato: accettato · Data: 2026-12-01

## Contesto
ksEditor (SDK Kunos) converte FBX in KN5. È solo per Windows, non ha una modalità CLI documentata
e richiede passaggi manuali (shader, `.fbx.ini`). Esistono build modificate con CLI
(`ksEditorAt`), senza licenza e con un'affidabilità dichiaratamente non testata in modalità track
([source-research.md](../source-research.md) §2.7).

## Opzioni
1. Automatizzare ksEditor ufficiale (FBX + `.fbx.ini` + UI automation).
2. Usare `ksEditorAt` da riga di comando.
3. Scrivere il KN5 direttamente in Python.

## Decisione
Opzione 3.

## Motivazione
- Funziona in modalità headless, anche fuori da Windows, ed è testabile in CI.
- Nessuna dipendenza da binari proprietari o modificati (rischio legale e di sicurezza).
- Il layout è ben compreso: quattro implementazioni indipendenti concordano.
- L'automazione della UI di ksEditor sarebbe fragile e non verificabile.

## Conseguenze
- Ci assumiamo la responsabilità di conoscere il formato: ogni campo ha una certezza documentata.
- Funzioni che ksEditor offre "gratis" (DDS, LOD, preview degli shader) vanno reimplementate o rimandate.
- ksEditor resta utile come **oracolo di confronto** manuale (testing-strategy §5).

## Questioni aperte
- Campi a semantica ignota (kn5-format §10) potrebbero richiedere valori particolari che ksEditor imposta.
