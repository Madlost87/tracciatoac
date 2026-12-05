# Modello dati lato Blender

Come l'adapter (`addon/blender_adapter.py`) interpreta la scena. Tutto ciò che non è
descritto qui viene ignorato, di solito con un avviso.

## Oggetti

| Oggetto Blender | Condizione | Risultato KN5 |
|---|---|---|
| qualsiasi | nome che inizia con `__` | ignorato (convenzione di MOP) |
| qualsiasi | `visible_get()` falso (nascosto nel view layer) | ignorato |
| `EMPTY` | nome `AC_*` | `DummyNode` figlio della radice, matrice mondo convertita |
| non `EMPTY` | nome `AC_*` | errore `HELPER_IS_MESH` |
| `MESH` | — | uno o più `MeshNode` in spazio mondo AC |
| `CURVE`, `SURFACE`, `META`, `FONT` | — | avviso `OBJ_UNSUPPORTED` (va convertito in mesh) |
| `EMPTY` non `AC_*`, luci, camere | — | ignorati (la gerarchia è appiattita) |

Ordine: per nome (output deterministico).

## Nomi e superfici fisiche

`<numero ≥ 1><CHIAVE>[_<suffisso>]`, per esempio `1ROAD_main`, `2WALL_inner`, `1PITS-ZONE_a`.
La chiave termina al primo `_`. Le mesh il cui nome non segue questa forma sono solo visive.
Il nome del nodo KN5 coincide con il nome dell'oggetto, più `_SUB<n>` se viene suddiviso.

Per l'MVP le mesh visive e quelle fisiche coincidono. Separare mesh di collisione invisibili è
in [roadmap](roadmap.md) (richiede di chiarire `isRenderable`/`isVisible`, vedi kn5-format §10).

## Geometria

1. `obj.evaluated_get(depsgraph)` → modificatori applicati.
2. `bpy.data.meshes.new_from_object(..., preserve_all_data_layers=True)` → **copia** temporanea.
3. `bmesh.ops.triangulate(quad_method="BEAUTY", ngon_method="BEAUTY")` sulla copia.
4. `calc_tangents(uvmap=<UV attiva>)` se esiste una UV map.
5. Per ogni loop: posizione del vertice (locale), `corner_normals`, UV, tangente.
6. `loop_triangles` → triangoli e indice di slot del materiale.
7. `bpy.data.meshes.remove(copia)` in `finally`.
8. `core.geometry.bake_mesh`: `matrix_world`, conversione degli assi, deduplicazione dei vertici,
   suddivisione per materiale e per limite di vertici, bounding sphere.

Solo la UV map **attiva** viene esportata; KN5 ha un solo canale UV per vertice.
Senza UV: avviso `GEO_NO_UV`, UV (0,0), tangente (1,0,0).

## Materiali

- Si esportano i materiali usati da almeno uno slot di una mesh esportata, ordinati per nome.
- Shader: `ksPerPixel` con il preset di `kn5/presets.py`, salvo override in `ac_track.json`
  (`materials.<nome>.shader` e `materials.<nome>.properties`).
- Texture: l'Image Texture collegata a "Base Color" del Principled BSDF; in mancanza, la
  prima Image Texture del node tree. Diventa `txDiffuse` nello slot 0.
- Slot vuoto usato da facce: errore `MAT_EMPTY_SLOT`. Oggetto senza materiali: errore `MAT_NONE`.

## Immagini

| Sorgente | Risultato |
|---|---|
| immagine packed, contenuto PNG o DDS | incorporata così com'è |
| file su disco (`bpy.path.abspath`), PNG o DDS | incorporato |
| immagine generata/non salvata | errore `TEX_SOURCE` |
| altro formato (JPG, TGA, EXR…) | errore `TEX_FORMAT`: salvarla come PNG |

Il nome nel KN5 è il nome dell'immagine Blender con l'estensione coerente al contenuto.
L'adapter non modifica mai le immagini (MOP invece fa pack/unpack su una copia).

## Proprietà di scena

`Scene.ac_track` (`addon/properties.py`): slug, nome, autore, descrizione, box,
percorso di `ac_track.json`, cartella di output, `content/tracks`, cartella di backup.
Se `config_path` è impostato, il JSON prevale sui campi del pannello.

Attenzione: `tracks_dir` viene salvato nel `.blend`. Non committare `.blend` con
percorsi personali; meglio usare `ac_track.local.json` (ignorato da git) o la CLI.
