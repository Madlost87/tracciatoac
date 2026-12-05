# Rischi

Probabilità/impatto: A alta, M media, B bassa.

## Tecnici

| # | Rischio | P | I | Mitigazione | Stato |
|---|---|---|---|---|---|
| T1 | Il gioco rifiuta il nostro KN5 nonostante il round-trip corretto | M | A | layout confermato da 4 fonti; scrittura conservativa (v5, valori di default come MOP/KIN); checklist in gioco; confronto con ksEditor | aperto |
| T2 | Orientamento degli helper sbagliato (auto girata di 180°) | M | M | convenzione H-ORIENT isolata in un punto, hint sempre visibile, passo 6 della checklist | aperto |
| T3 | UV capovolte | B | M | `1−v` (KIN, CM); passo 7 della checklist | aperto |
| T4 | Winding invertito, facce invisibili | B | A | rotazione propria; scala negativa gestita; passo 8 | aperto |
| T5 | `lodOut = 0` interpretato come "mai visibile" | B | A | KIN usa 0 su circuiti funzionanti; se smentito, impostare un valore grande | aperto |
| T6 | Texture PNG senza mipmap: aliasing o prestazioni scarse | A | B | accettabile per l'MVP; DDS in M2 | accettato |
| T7 | Ridefinire ROAD/GRASS in `surfaces.ini` cambia il comportamento rispetto a quelle di sistema | B | M | valori comunitari; verifica dei punti 9–10 | aperto |
| T8 | `map.png` senza `map.ini` crea problemi all'app mappa o al log | M | B | annotato; controllo del log al passo 4 | aperto |
| T9 | Prestazioni dell'adapter in Python puro su mesh grandi (milioni di triangoli) | A | M | MVP piccolo; numpy/foreach_get in M3; streaming writer | accettato per ora |
| T10 | Memoria: KN5 interamente in RAM | M | M | streaming writer in M3 | accettato |
| T11 | API Blender che cambiano (5.x → 6.x: `use_nodes`, `corner_normals`, `calc_tangents`) | M | M | API confinate in `blender_adapter.py` e build script; test headless in CI su più versioni | aperto |
| T12 | Hash golden diverso su altre piattaforme (libm) | M | B | test strutturale separato; indagare prima di rigenerare | aperto |
| T13 | Nessun accesso a Windows/AC in questa fase: tutte le verifiche in gioco sono pendenti | A | A | criteri MVP espliciti; nessuna dichiarazione di compatibilità | aperto |
| T14 | Tangenti MikkTSpace e deduplicazione: più vertici del necessario | B | B | tolleranza 1e-3 sulle tangenti | mitigato |

## Legali e di progetto

| # | Rischio | P | I | Mitigazione |
|---|---|---|---|---|
| L1 | Copia involontaria di codice con licenza incompatibile (Ms-PL di actools) | B | A | nessuna copia; regola in CONTRIBUTING; licenze in [licensing.md](licensing.md) |
| L2 | Contenuti Kunos finiti nel repository (KN5 o texture di test) | M | A | `.gitignore` restrittivo; golden generati; verifica in review |
| L3 | Uso dello strumento per estrarre o decifrare contenuti protetti | B | A | reader che rifiuta i file cifrati; nessuna funzione di decifratura |
| L4 | Installazione che distrugge dati dell'utente | B | A | dry-run di default, manifest, nessuna sovrascrittura di cartelle altrui, backup esterno, ripristino in caso di errore |
| L5 | Percorsi personali nel repository (nei `.blend` o nei JSON) | M | B | `*.local.json` ignorati; avviso nella documentazione; scene demo generate senza percorsi (immagini packed, `filepath` vuoto) |
| L6 | Confusione con prodotti ufficiali o marchi | B | M | disclaimer in README e licensing.md |

## Strade reali (OSM)

| # | Rischio | P | I | Mitigazione |
|---|---|---|---|---|
| G1 | Planimetria OSM imprecisa (1–3 m, curve a corde) | A | M | spline per i nodi; `--smooth` con scostamento riportato; in futuro correzione con GPX o ortofoto |
| G2 | Strada piatta finché manca il DTM: guida irrealistica | certa | A | prossimo passo M-GEO-2 |
| G3 | DTM grezzo (30 m) o rumoroso: gradini e dossi finti | M | A | usare LiDAR 1–2 m; levigatura del profilo con pendenza massima |
| G4 | Cronometraggio A→B non funzionante | M | M | documentato; test in gioco limitato a guida e spawn |
| G5 | Violazione ODbL (manca l'attribuzione) | B | M | attribuzione automatica in `ui_track.json`; documentazione |
| G6 | Coordinate reali dell'utente finite nel repo o inviate a terzi | M | M | `.gitignore`; rete solo con `osm-fetch` esplicito e solo gli id; messaggi di avviso |
| G7 | Bordi della carreggiata che si piegano nei tornanti stretti | M | M | avviso `CL_TIGHT_TURN`; correggere a mano |
