# 0005 — Strategia per texture e DDS

Stato: accettato · Data: 2026-12-01

## Contesto
I KN5 incorporano file immagine completi. Kunos usa DDS (compressione BCn, mipmap). moppius e KinG
incorporano PNG nei circuiti. Generare DDS richiede un encoder BCn: non esiste nella libreria standard,
e Blender non salva DDS.

## Opzioni
1. Solo PNG/DDS già pronti (passthrough), MVP.
2. Encoder DDS interno (BC1/BC3 in Python puro: lento).
3. Strumento esterno (texconv di DirectXTex, nvcompress) chiamato su richiesta.
4. DDS non compresso (A8R8G8B8) con mipmap generate in Python.

## Decisione
MVP: opzione 1. Accettiamo PNG e DDS esistenti, rifiutiamo gli altri formati con un errore chiaro.
Prossimo passo (M2): valutare l'opzione 4 come default sicuro senza dipendenze, e la 3 come
opzione esplicita con un percorso configurato dall'utente (mai scaricata automaticamente).

## Motivazione
Il PNG funziona negli exporter usati dalla comunità ed è sufficiente per verificare l'MVP. Introdurre ora un
encoder aggiungerebbe un'incognita al primo test in gioco.

## Conseguenze
- Nessuna mipmap: possibile aliasing a distanza (rischio T6). Il validatore emette `TEX_PNG`.
- L'adapter non modifica mai le immagini della scena.

## Questioni aperte
- Formati DDS accettati dal motore (DX10 header? BC7?) da verificare in gioco.
- Limite pratico di dimensione delle texture.
