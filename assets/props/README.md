# Texture di recinzioni e arredo stradale

Tutte originali, generate con numpy da `scripts/make_roadside_textures.py` (nessuna
foto o risorsa esterna):

```powershell
..\tools\blender-4.5.9-windows-x64\blender.exe --background --factory-startup --python-exit-code 2 --python scripts\make_roadside_textures.py -- --out assets\props
```

| File | Uso |
|---|---|
| `fence_mesh_green.png` | rete a maglia romboidale verde, 1,5 m; un pannello da 2,5 m per ripetizione |
| `fence_panel_green.png` | pannello elettrosaldato verde con due pieghe a V |
| `fence_bars_iron.png` | ringhiera a sbarre con punte, 1,2 m, poca ruggine |
| `fence_wood.png` | metà alta: staccionata a due traverse; metà bassa: paletti con tre fili |
| `roadside_props.png` | atlante 512 × 512 opaco dell'arredo; regioni in `track/props_atlas.py` |
| `fence_ivy.png` | edera che ricade su un muro, 2,5 × 1,4 m (`muro_edera`) |
| `fence_flowers.png` | aiuola fiorita, 2,5 × 0,6 m (`aiuola`) |
| `fence_laurel.png` | siepe di lauro potata, 2,5 × 1,6 m (`siepe_lauro`) |
| `fence_bramble.png` | siepe spontanea di rovi e sambuco, 2,5 × 1,5 m (`siepe_spontanea`) |
| `fence_lavender.png` | fila di lavanda, 2,5 × 0,7 m (`muretto_secco_lavanda`) |
| `fence_vineyard_posts.png` | testata di vigneto: palo in cemento e quattro fili, 2,5 × 1,8 m (`vigneto_pali`) |
| `fence_wire_square.png` | palo di castagno e rete quadra da 10 cm, 2,5 × 1,2 m (`rete_pali_legno`) |
| `fence_cross.png` | staccionata di castagno con croci di Sant'Andrea, 2,5 × 1,1 m (`staccionata_croce`) |
| `fence_chain.png` | catena di ferro fra due paracarri, 2,5 × 0,7 m (`paracarri_catena`; i paracarri sono scatole) |

Le recinzioni (1024 × 512, con alpha) diventano materiali `mat_cutout_fence_*` con alpha
test (`ksAlphaRef` 0,3); il paletto sta a u = 0. Il carattere dei cartelli di località è
un 5 × 7 a blocchi disegnato nello script.

Le nove texture `fence_ivy` … `fence_chain` (1024 × 512, con alpha) servono ai dieci moduli
di confine dei prati aperti (`track/boundary_modules.py`, `assets/mizzole-boundaries.json`);
una ripetizione ogni 2,5 m, palo (se c'è) a u = 0. Sono generate dopo l'atlante, così le
texture più vecchie restano identiche.
