# 0002 — KN5 v5 come primo target

Stato: accettato · Data: 2026-12-01

## Contesto
Esistono KN5 v5 e v6. La v6 aggiunge un `int32` dopo la versione, di significato ignoto.
Content Manager scrive v5 di default (`Kn5ActualVersion = 5`); moppius scrive v5; KinG-InFeT scrive v6 con 0.

## Opzioni
1. v5. 2. v6 con extra = 0. 3. Entrambe, selezionabili.

## Decisione
Scrivere solo **v5**. Il reader legge v5 e v6.

## Motivazione
v5 non contiene campi sconosciuti nell'header ed è la versione scritta da CM e dall'exporter Blender
più diffuso. La v6 non offre vantaggi noti a un circuito statico.

## Conseguenze
`write_kn5` rifiuta `version != 5` (`SUPPORTED_WRITE_VERSIONS`).

## Questioni aperte
- Cosa codifica `extra` nella v6? Va indagato su file v6 propri (es. ksEditor recente) prima di abilitare la scrittura.
