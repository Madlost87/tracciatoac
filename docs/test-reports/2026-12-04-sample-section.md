# Tratto campione 40–520 m: controlli offline

Data: 4 dicembre 2026. Windows, Blender 4.5.9 LTS, anteprime Cycles su GTX 1070.
Build in `build/mizzole-castagne/campione/` (progetto `project-campione.local.json`);
la versione installata nel gioco non è stata toccata. Nessuna prova in gioco.

## Esiti

- 194 test passati (1 saltato: Blender non trovato dal test headless), mypy pulito.
  Ruff segnala solo un avviso preesistente in `track/vine_texture.py` (B007).
- Esportazione: 0 errori, 7 avvisi (gli stessi di prima), 60 suggerimenti.
- Triangoli totali: 472.449, contro 476.261 della build precedente (−3.812).
  Nel tratto: rimossi 13.536 triangoli (198 pezzi di chiome e cespugli a sfera),
  aggiunti 9.724.
- Aggiunti: 31 + 13 stazioni di muro in sasso, 23 di muro intonacato, parapetti e
  ringhiera del ponticello, 15 paletti di recinzione, 5 alberi ripariali, 276 quad di
  fascia boscata su tre livelli, 18 alberi emergenti, 33 alberi da frutto, 104 filari di
  vigneto, 9 pali della linea elettrica, 262 ciuffi d'erba, 1.223 facce di prato verde.
- Sei nuove texture originali, la più grande 512×256; cinque con alpha binario.
- Anteprime prima/dopo: `campione-prima-*.png` (in `strada-larga/`) e
  `campione-dopo-*.png` (in `campione/`).

## Limiti

- Posizioni di muri, ponticello e pali indicative; la larghezza resta quella stimata ×1,5,
  più ampia della stradina reale.
- Il prato verde finisce con un bordo netto a 40 m e a 520 m (cambio materiale per faccia).
- Le sagome incrociate degli alberi si notano dall'alto; dalla strada sono credibili.
- Effetto di alpha-to-coverage, mipmap e FPS da verificare nel gioco.
