# Regole di validazione

Implementazione: `validation/rules.py` (Python puro) + `addon/blender_adapter.py`
(controlli che richiedono Blender) + `core/geometry.py`. Test: `tests/unit/test_validation.py`,
`tests/unit/test_geometry.py`.

Severità:
- **ERROR**: l'export si ferma e nessun file viene scritto. Il risultato non si caricherebbe
  o sarebbe sbagliato.
- **WARNING**: l'export prosegue; probabilmente funziona ma va controllato.
- **HINT**: suggerimento.

## Metadati
| Codice | Sev. | Regola |
|---|---|---|
| META_SLUG | E | slug `^[a-z0-9][a-z0-9_]{0,62}$` (cartella e KN5 sicuri su Windows) |
| META_NAME | E | nome non vuoto |
| META_PITBOXES | E | `pitboxes ≥ 1` e `≤ numero di AC_PIT_n` |
| META_STARTS | W | `pitboxes > numero di AC_START_n`: griglia di gara limitata |
| KN5_VERSION | E | solo v5 è scrivibile |

## Helper
| Codice | Sev. | Regola |
|---|---|---|
| HELPER_START_MISSING | E | manca `AC_START_0` |
| HELPER_PIT_MISSING | E | manca `AC_PIT_0` |
| HELPER_TIME_MISSING | E | nessun gate di cronometraggio: né `AC_TIME_0_L/R` (giro) né `AC_AB_START/FINISH_L/R` (A→B) |
| HELPER_TIME_UNPAIRED | E | un gate `AC_TIME_n` ha solo `_L` o solo `_R` |
| HELPER_AB_UNPAIRED | E | cronometraggio A→B incompleto: servono `AC_AB_START_L`, `AC_AB_START_R`, `AC_AB_FINISH_L` e `AC_AB_FINISH_R`; con la coppia A→B gli `AC_TIME_n` sono facoltativi |
| HELPER_HOTLAP_MISSING | H | manca `AC_HOTLAP_START_0` |
| HELPER_GAP | W | numerazione non contigua da 0 |
| HELPER_DUPLICATE | E | nome helper duplicato |
| HELPER_UNKNOWN | W | nome `AC_*` non riconosciuto (MOP: potrebbe impedire il caricamento di altri oggetti) |
| HELPER_IS_MESH | E | `AC_*` non è un empty |
| HELPER_HAS_CHILDREN | E | un helper ha figli |
| HELPER_SCALED | W | scala ≠ 1 |
| HELPER_MATRIX | E | matrice non affine o non finita |
| HELPER_ORIENTATION | H | sempre emesso finché l'orientamento non è verificato in gioco |

## Superfici
| Codice | Sev. | Regola |
|---|---|---|
| SURF_NO_ROAD | E | nessuna mesh `nROAD*`: nulla di guidabile |
| SURF_NO_WALL | W | nessuna mesh `nWALL*` |
| SURF_UNKNOWN_KEY | E | chiave non definita né nei default né in `ac_track.json` |
| SURF_ZERO_PREFIX | W | prefisso numerico 0 (la comunità richiede > 0) |
| SURF_LOWERCASE | W | chiave non maiuscola |
| SURF_BAD_NAME | W | inizia con una cifra ma non segue `<n><CHIAVE>[_…]` |

## Mesh e geometria
| Codice | Sev. | Regola |
|---|---|---|
| MESH_EMPTY | E | nessun triangolo |
| MESH_INDICES / MESH_INDEX_RANGE | E | indici non multipli di 3 o fuori intervallo |
| MESH_TOO_MANY_VERTICES | E | > 65 536 (non dovrebbe succedere: `bake_mesh` suddivide) |
| MESH_MATERIAL_RANGE | E | indice di materiale non valido |
| MESH_NON_FINITE | E | NaN o infiniti |
| MESH_ZERO_NORMAL | W | normali di lunghezza zero |
| MESH_DUPLICATE_NAME | W | più nodi con lo stesso nome |
| NAME_CHARS | W | nome non ASCII o con spazi |
| GEO_SPLIT | W | mesh suddivisa per il limite di vertici |
| GEO_MIRRORED | W | scala negativa: winding invertito |
| GEO_NO_UV | W | nessuna UV map |
| GEO_SINGULAR_TRANSFORM | E | scala zero su un asse |
| SCALE_TOO_SMALL / SCALE_TOO_LARGE | W | estensione orizzontale < 20 m o > 30 km: unità sbagliate? |
| UNIT_SYSTEM / UNIT_SCALE | W | scena non metrica o `scale_length ≠ 1` (adapter) |
| OBJ_UNSUPPORTED | W | curve, testo ecc. non convertiti (adapter) |

## Materiali e texture
| Codice | Sev. | Regola |
|---|---|---|
| MAT_NONE | E | oggetto mesh senza materiali (adapter) |
| MAT_EMPTY_SLOT | E | facce assegnate a uno slot vuoto |
| MAT_UNKNOWN | E | materiale non esportato |
| MAT_NO_TEXTURE | W | materiale senza texture |
| MAT_MISSING_TEXTURE | E | mapping verso una texture non incorporata |
| TEX_SOURCE | E | immagine non salvata e non packed (adapter) |
| TEX_FORMAT | E | contenuto né PNG né DDS |
| TEX_TOO_LARGE | W | lato > 8192 px |
| TEX_NPOT | H | dimensioni non potenze di due |
| TEX_PNG | H | PNG senza mipmap: DDS preferibile |
| TEX_UNUSED | H | texture incorporata non usata |

## Strade reali (OSM)
| Codice | Sev. | Regola |
|---|---|---|
| OSM_NOT_HIGHWAY | W | la way non ha il tag `highway=*` |
| OSM_BRIDGE / OSM_TUNNEL | W | ponte o galleria: da modellare a mano |
| OSM_WIDTH_DEFAULT | W | larghezza presa dal default del tipo di strada |
| OSM_WIDTH_VARIES | W | larghezze diverse tra le way; usata la mediana |
| CL_FLAT | W | nessuna quota: strada piatta |
| CL_MIN_RADIUS | H | raggio di curva minimo (finestra di 10 m) |
| CL_TIGHT_TURN | W | raggio < metà larghezza + 1 m: i bordi si piegano |
| CL_SMOOTH_SHIFT / CL_SMOOTH_LARGE | H / W | scostamento introdotto dalla levigatura (> 1 m = avviso) |
| ROAD_NO_WALLS | W | strada senza barriere |

Errori bloccanti (eccezioni `OsmError` / `CenterlineError`, exit code 2): way mancanti, nodi mancanti,
diramazioni, interruzioni, way chiuse dentro una catena, nodo di inizio o fine fuori dal percorso,
larghezza non plausibile (< 2 m o > 30 m), file troppo grandi (> 200 MB), centerline malformata.

## Self-check
| Codice | Sev. | Regola |
|---|---|---|
| SELFCHECK | E | il KN5 riletto ha conteggi diversi da quelli scritti (indicherebbe un bug del writer) |

## Controlli non ancora implementati (candidati)
- Helper `AC_START_n` sopra una superficie `ROAD`/`PIT` (raycast verticale sulle mesh fisiche).
- Coppie `AC_TIME_n_L/R` e `AC_AB_*_L/R` ai lati opposti della strada.
- Mesh fisiche con normali rivolte verso il basso.
- Triangoli degeneri e vertici duplicati con UV identiche.
- Budget di triangoli e draw call per nodo.
