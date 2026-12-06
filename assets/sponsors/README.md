# Texture dei cartelloni degli sponsor

Scritte e loghi degli sponsor dell'evento rappresentato nel tracciato, stampati sui
cartelloni a bordo strada (tipo di arredo `sponsor` in `assets/mizzole-furniture-streetview.json`,
vedi `docs/manuale/07-scenografia.md` §7.7).

| File | Pixel | Variante | Uso |
|---|---|---|---|
| `sponsor_md_banner.png` | 1024 × 512 | `md_banner` | striscione 2,6 × 1,3 m: Carrozzeria Autofficina Revisioni MD |
| `sponsor_sempre_se.png` | 1024 × 512 | `sempre_se` | striscione 2,6 × 1,3 m: Gruppo Sempre Se' Mizzole |
| `sponsor_md_logo.png` | 512 × 512 | `md_logo` | cartello quadrato 0,9 m con il logo MD |

Nella build ogni variante ha il suo materiale `mat_sponsor_<variante>` e il suo oggetto
`SCENERY_props_sponsor_<variante>`, senza collisione. Se il file manca, la stampa di
quella variante non viene disegnata (restano i paletti).

## Come si rigenerano

Le immagini di partenza fornite dagli sponsor **non sono nel repository**. Dello
striscione MD, che è una foto con persone, si usano solo le scritte e il logo; le persone
non compaiono in nessuna texture. Con le immagini in una cartella (`md_banner.png`,
`md_logo.png`, `sempre_se.png`):

```powershell
..\tools\blender-4.5.9-windows-x64\blender.exe --background --factory-startup --python scripts\make_sponsor_textures.py -- --src <cartella>
```

Lo script (`scripts/make_sponsor_textures.py`) ritaglia dallo striscione MD solo il blocco
di scritte e lo ridisegna bianco su magenta pieno con il logo a destra; mette il logo MD su
bianco nel cartello quadrato e il logo Sempre Se' due volte sul suo giallo. Ogni tela ha
un bordo colorato (il retro dei cartelloni usa quel colore) e lato potenza di due.

## Diritti

I loghi e le scritte appartengono ai rispettivi titolari e sono usati come sponsor
dell'evento. **Sono esclusi dalla licenza del progetto** (GPL-3.0-or-later e licenze dei
dati): nessun diritto di riuso è concesso. Per un altro tracciato vanno tolti o sostituiti
con immagini proprie. Vedi anche `ATTRIBUZIONI.md`.
