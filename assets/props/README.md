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

Le recinzioni (1024 × 512, con alpha) diventano materiali `mat_cutout_fence_*` con alpha
test (`ksAlphaRef` 0,3); il paletto sta a u = 0. Il carattere dei cartelli di località è
un 5 × 7 a blocchi disegnato nello script.
