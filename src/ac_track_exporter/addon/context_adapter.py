"""Lightweight massing from open OSM footprints, with original materials."""

from __future__ import annotations

import math
import random
from collections.abc import Callable
from typing import Any

from mathutils import Vector
from mathutils.bvhtree import BVHTree

from ..core.model import Vec3
from ..geo.projection import LocalFrame
from ..scenespec import SceneSpec, SpecMesh
from ..track.images import encode_png_rgba
from ..track.surface_textures import surface_texture
from .scenery_adapter import _texture


def open_context(
    scene: SceneSpec,
    features: list[dict[str, Any]],
    frame: LocalFrame,
    nearest: Callable[[float, float, float], tuple[float, float, int]],
    widths: tuple[float, ...],
) -> tuple[SceneSpec, dict[str, int], list[tuple[float, float, float, float]]]:
    # Roof height and facade module size for seven rural building variants.
    building_styles = ((0.35, 7.5), (.85, 5.2), (1.15, 6.8), (1.5, 6.0),
                       (1.9, 7.0), (2.25, 5.7), (2.6, 8.0))
    facade_scales: dict[tuple[str,int], float] = {}
    near_palettes = {
        "facades_warm": (198,179,149),
        "facades_cream": (202,195,174),
        "facades_rose": (184,154,139),
    }
    # Palette, shutters, opening width, frontage repeat, roof form.
    street_houses = {
        "avorio": ((217,209,187),(92,68,46),.24,5.6,"hip"),
        "sabbia": ((202,183,149),(80,70,53),.19,7.1,"gable"),
        "giallo_paglia": ((221,195,137),(75,64,43),.21,6.2,"hip"),
        "ocra": ((197,159,107),(56,66,47),.18,7.6,"gable"),
        "rosa_antico": ((194,158,148),(83,71,57),.22,5.4,"hip"),
        "terracotta_chiara": ((192,134,107),(65,60,44),.17,6.8,"gable"),
        "grigio_calcare": ((185,180,167),(94,76,51),.19,6.4,"hip"),
        "tortora": ((183,163,148),(65,58,51),.23,5.2,"gable"),
        "bianco_calce": ((224,219,199),(64,78,56),.20,7.8,"hip"),
        "salvia": ((181,187,154),(84,65,49),.25,4.9,"gable"),
    }
    facade_keys = ("facades", *near_palettes, *street_houses)
    house_counts: dict[str,int] = {}
    building_km: dict[int,int] = {}
    # Use mapped building types where available; generic footprints keep local variation.
    profiles = {
        "hut": (2.6, 1), "roof": (3.1, 0), "farm_auxiliary": (4.0, 4),
        "industrial": (5.5, 0), "church": (8.5, 6), "detached": (5.6, 3),
        "school": (7.0, 2), "apartments": (8.4, 2), "greenhouse": (2.8, 1),
    }
    ground = next(m for m in scene.meshes if m.name == "3GRASS_terrain")
    bvh = BVHTree.FromPolygons(ground.positions, ground.faces, all_triangles=True)
    batches: dict[str, tuple[list[Vec3], list[tuple[int, ...]]]] = {
        k: ([], []) for k in (*facade_keys, "roofs", "walls", "concrete", "vines",
                            "church_body", "church_trim", "church_door", "church_clock")
    }
    counts = {"buildings": 0, "wall_sections": 0, "vine_rows": 0, "road_conflicts_omitted": 0}
    excluded = []
    mapped_types: dict[str, int] = {}

    def height(x: float, y: float) -> float | None:
        hit, _, _, _ = bvh.ray_cast(Vector((x, y, 10000)), Vector((0, 0, -1)), 20000)
        return float(hit[2]) if hit else None

    def conflicts(line: list[tuple[float, float]]) -> bool:
        for a,b in zip(line,line[1:],strict=False):
            steps = max(1,math.ceil(math.dist(a,b)))
            for j in range(steps+1):
                t = j/steps
                distance,_,i = nearest(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,30)
                if distance < widths[i]/2+.45:
                    return True
        return False

    def append(kind: str, points: list[Vec3], faces: list[tuple[int, ...]]) -> None:
        verts, polygons = batches[kind]
        offset = len(verts)
        verts.extend(points)
        polygons.extend(tuple(offset + i for i in face) for face in faces)

    for feature in features:
        tags = feature["tags"]
        line = [frame.to_local(p[1], p[0]) for p in feature["coordinates"]]
        if len(line) < 2:
            continue
        cx, cy = sum(p[0] for p in line) / len(line), sum(p[1] for p in line) / len(line)
        vineyard = tags.get("landuse") == "vineyard"
        dist, _, road_sample = nearest(cx, cy, 430 if vineyard else 180)
        if dist > (420 if vineyard else 150):
            continue
        if "building" in tags and line[0] == line[-1]:
            if conflicts(line):
                counts['road_conflicts_omitted'] += 1
                continue
            line = line[:-1]
            area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(line, line[1:] + line[:1], strict=True))
            if area < 0:
                line.reverse()
            if len(line) < 3 or len(line) > 60:
                continue
            building_type = str(tags["building"])
            if building_type in {"collapsed", "ruins", "construction"}:
                continue
            building_height, style_index = profiles.get(building_type, (6.0, None))
            levels = str(tags.get("building:levels", ""))
            if levels.isdigit():
                building_height = max(2.6, min(15.0, float(levels) * 3.0))
            hits = [height(x, y) for x, y in line]
            if any(z is None for z in hits):
                continue
            base = min(z for z in hits if z is not None) - 0.3
            top = max(z for z in hits if z is not None) + building_height
            points = [(x, y, base) for x, y in line] + [(x, y, top) for x, y in line]
            n = len(line)
            faces = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
            if style_index is None:
                style_index = random.Random(round(cx*1000)+round(cy*1000)*100003).randrange(len(building_styles))
            roof_height, module_scale = building_styles[style_index]
            facade_key = tuple(near_palettes)[style_index % len(near_palettes)] if dist < 38 else "facades"
            roof_form = "hip"
            if dist < 62 and building_type in {"yes","detached","apartments"} and feature.get("id") != 141959185:
                facade_key = tuple(street_houses)[sum(house_counts.values()) % len(street_houses)]
                _,_,_,module_scale,roof_form = street_houses[facade_key]
                house_counts[facade_key] = house_counts.get(facade_key,0) + 1
            first_face = len(batches[facade_key][1])
            if feature.get("id") == 141959185:
                append("church_body", points, faces)
            else:
                facade_scales.update(((facade_key,first_face+i),module_scale) for i in range(len(faces)))
                append(facade_key, points, faces)
            kilometer = road_sample//500
            building_km[kilometer] = building_km.get(kilometer,0)+1
            roof = [(x, y, top) for x, y in line] + [(cx, cy, top + roof_height)]
            if roof_form == "gable" and n == 4:
                # Ridge joins midpoints of the short ends of a four-corner footprint.
                start = 1 if math.dist(line[0],line[1]) > math.dist(line[1],line[2]) else 0
                corners = [roof[(start+i)%4] for i in range(4)]
                ridge = [((a[0]+b[0])/2,(a[1]+b[1])/2,top+roof_height)
                         for a,b in ((corners[0],corners[1]),(corners[2],corners[3]))]
                append("roofs",corners+ridge,[(1,2,5,4),(3,0,4,5)])
                append(facade_key,[corners[0],corners[1],ridge[0],corners[2],corners[3],ridge[1]],
                       [(0,1,2),(3,4,5)])
                end = len(batches[facade_key][1])
                facade_scales[facade_key,end-2] = module_scale
                facade_scales[facade_key,end-1] = module_scale
            else:
                append("roofs", roof, [(i, (i + 1) % n, n) for i in range(n)])
            if feature.get("id") == 141959185:
                # The north-facing end of the mapped church fronts Piazza Marconi.
                fa = frame.to_local(45.491954,11.1061303)
                fb = frame.to_local(45.4919823,11.1062785)
                tangent = Vector((fb[0]-fa[0],fb[1]-fa[1],0)).normalized()
                front = Vector((-tangent.y,tangent.x,0))
                mid = Vector(((fa[0]+fb[0])/2,(fa[1]+fb[1])/2,0))
                if front.dot(Vector((cx,cy,0))-mid)>0:
                    front.negate()

                def point(center, x, depth, z, tangent=tangent, front=front):
                    return tuple(center + tangent*x + front*depth + Vector((0,0,z)))

                def panel(kind, center, width, lo, hi, depth, tangent=tangent, front=front):
                    positions = [point(center,x,depth,z) for x,z in
                                 ((-width/2,lo),(width/2,lo),(width/2,hi),(-width/2,hi))]
                    face = (3,2,1,0) if tangent.cross(Vector((0,0,1))).dot(front)<0 else (0,1,2,3)
                    append(kind,positions,[face])

                # Set the campanile just inside the front corner and keep the plaza clear.
                tower = mid+tangent*4.6-front*1.65
                footprint = [point(tower,x,y,base) for x,y in
                             ((-1.6,-1.6),(1.6,-1.6),(1.6,1.6),(-1.6,1.6))]
                if not conflicts([(x,y) for x,y,_ in footprint+footprint[:1]]):
                    tower_top = base+15.0
                    coords = footprint+[(x,y,tower_top) for x,y,_ in footprint]
                    sides = [(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]
                    if tangent.cross(front).z < 0:
                        sides = [tuple(reversed(f)) for f in sides]
                    append("walls",coords,sides)
                    apex = tuple(tower+Vector((0,0,tower_top+4.1)))
                    roof_faces = [(i,(i+1)%4,4) for i in range(4)]
                    if tangent.cross(front).z < 0:
                        roof_faces = [tuple(reversed(f)) for f in roof_faces]
                    append("roofs",coords[4:]+[apex],roof_faces)
                    panel("church_clock",tower,1.48,base+10.35,base+11.83,1.87)
                    for lateral in (-.48,.48):
                        panel("church_door",tower+tangent*lateral,.47,base+12.1,base+14.0,1.87)
                facade = mid-tangent*1.7
                pediment = [point(mid,x,.035,z) for x,z in ((-5.3,top-.12),(5.3,top-.12),(0,top+2.35))]
                pediment_face = (2,1,0) if tangent.cross(Vector((0,0,1))).dot(front)<0 else (0,1,2)
                append("church_trim",pediment,[pediment_face])
                panel("church_door",facade,1.7,base+.5,base+3.45,.025)
                panel("church_trim",facade,2.4,base+3.48,base+3.83,.08)
                panel("church_door",facade,.87,base+5.0,base+6.6,.025)
                for lateral in (-2.0,2.0):
                    panel("church_trim",facade+tangent*lateral,.3,base+.4,base+7.75,.045)
            excluded.append((min(p[0] for p in line) - 4, min(p[1] for p in line) - 4,
                             max(p[0] for p in line) + 4, max(p[1] for p in line) + 4))
            counts["buildings"] += 1
            mapped_types[building_type] = mapped_types.get(building_type, 0) + 1
        elif tags.get("barrier") in ("wall", "retaining_wall", "fence", "hedge"):
            for a, b in zip(line, line[1:], strict=False):
                if conflicts([a,b]):
                    counts['road_conflicts_omitted'] += 1
                    continue
                length = math.dist(a, b)
                if length < 0.1 or length > 80:
                    continue
                za, zb = height(*a), height(*b)
                if za is None or zb is None:
                    continue
                nx, ny = -(b[1] - a[1]) / length * 0.12, (b[0] - a[0]) / length * 0.12
                points = [(a[0] - nx, a[1] - ny, za), (b[0] - nx, b[1] - ny, zb),
                          (b[0] + nx, b[1] + ny, zb), (a[0] + nx, a[1] + ny, za)]
                _, _, road_sample = nearest((a[0]+b[0])/2, (a[1]+b[1])/2, 80)
                tall_concrete = tags.get("barrier") == "retaining_wall" and 3425 <= road_sample <= 3560
                wall_height = 2.0 if tall_concrete else .60 if tags.get("barrier") == "wall" else 1.10
                points += [(x, y, z + wall_height) for x, y, z in points]
                append("concrete" if tall_concrete else "walls", points, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6),
                                         (3, 0, 4, 7), (4, 5, 6, 7)])
                counts["wall_sections"] += 1
        elif tags.get("landuse") == "vineyard" and line[0] == line[-1]:
            low, high = min(p[1] for p in line), max(p[1] for p in line)
            spacing = 4 if dist < 155 else 7
            for y in range(math.ceil(low / spacing)*spacing, math.ceil(high), spacing):
                crossings = []
                for a, b in zip(line, line[1:], strict=False):
                    if (a[1] > y) != (b[1] > y):
                        crossings.append(a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]))
                crossings.sort()
                for left, right in zip(crossings[::2], crossings[1::2], strict=False):
                    if right - left < 3:
                        continue
                    row_drawn = False
                    segment = 6 if dist < 155 else 10
                    for x in range(math.ceil(left), math.floor(right), segment):
                        distance, _, i = nearest(x, y, 34)
                        if distance < widths[i]/2+2:
                            continue
                        z1, z2 = height(x, y), height(min(x + segment, right), y)
                        if z1 is None or z2 is None:
                            continue
                        append("vines", [(x, y - 0.25, z1 - 0.02), (min(x + segment, right), y - 0.25, z2 - 0.02),
                                         (min(x + segment, right), y + 0.25, z2 + 1.6), (x, y + 0.25, z1 + 1.6)],
                               [(0, 1, 2, 3), (3, 2, 1, 0)])
                        row_drawn = True
                    counts["vine_rows"] += int(row_drawn)
    meshes = list(scene.meshes)
    material = {"facades": "mat_facade", "roofs": "mat_roof", "walls": "mat_stone",
                "concrete": "mat_concrete", "vines": "mat_vine",
                "church_body": "mat_church_trim", "church_trim": "mat_church_trim", "church_door": "mat_church_door",
                "church_clock": "mat_church_clock"}
    material.update({key: "mat_"+key for key in (*near_palettes,*street_houses)})
    for key, (verts, faces) in batches.items():
        if faces:
            uvs = []
            for face_index, face in enumerate(faces):
                a, b = verts[face[0]], verts[face[1]]
                dx, dy = b[0]-a[0], b[1]-a[1]
                length = max(math.hypot(dx,dy), .01)
                if key == "church_clock":
                    lo = min(verts[i][2] for i in face)
                    hi = max(verts[i][2] for i in face)
                    uvs.append(tuple((int(i%4 in (1,2)),(verts[i][2]-lo)/(hi-lo)) for i in face))
                elif key == "vines":
                    uvs.append(tuple(((verts[i][0] % 6000)/6, 1.0 if i%4 >= 2 else 0.0) for i in face))
                elif key == 'roofs':
                    uvs.append(tuple((verts[i][0]/3, verts[i][1]/3) for i in face))
                else:
                    scale = facade_scales[key,face_index] if key in facade_keys else 3
                    uvs.append(tuple((((verts[i][0]-a[0])*dx+(verts[i][1]-a[1])*dy)/length/scale,
                                      (verts[i][2]-a[2])/scale) for i in face))
            meshes.append(SpecMesh(f"CONTEXT_{key}", material[key], verts, faces, uvs))
    textures, mappings = dict(scene.textures), dict(scene.material_textures)
    for key, color, seed in [("facade", (195, 183, 156), 20), ("roof", (127, 66, 42), 21),
                             ("stone", (146, 140, 123), 22), ("concrete", (160, 155, 140), 37)]:
        textures[f"{key}.png"] = _texture(color, seed)
        mappings[f"mat_{key}"] = f"{key}.png"
    for key,color in (("church_trim",(199,188,167)),("church_door",(55,44,37))):
        textures[key+".png"] = _texture(color,98)
        mappings["mat_"+key] = key+".png"
    clock = []
    for y in range(64):
        for x in range(64):
            dx,dy = x-31.5,y-31.5
            radius = math.hypot(dx,dy)
            tick = radius>21 and abs(math.sin(6*math.atan2(dy,dx)))<.17
            hand = (abs(dx)<1.4 and -16<dy<1) or (0<dx<12 and abs(dy-.55*dx)<1.25)
            c = 62 if radius>27 or tick or hand else 208
            clock.append((c,c,max(0,c-5),255))
    textures["church_clock.png"] = encode_png_rgba(64,64,clock)
    mappings["mat_church_clock"] = "church_clock.png"

    from ..track.vine_texture import vine_texture
    textures["vine.png"] = vine_texture()
    mappings["mat_vine"] = "vine.png"
    for key,color in near_palettes.items():
        textures[key+".png"] = surface_texture("facade",256,color)
        mappings["mat_"+key] = key+".png"
    for key,(color,shutters,window,_,_) in street_houses.items():
        textures[key+".png"] = surface_texture("facade",256,color,shutters,window)
        mappings["mat_"+key] = key+".png"
    counts.update({f"house_style_{key}": count for key,count in house_counts.items()})
    counts.update({f"buildings_band_{km}":count for km,count in sorted(building_km.items())})
    counts.update({f"building_{kind}": count for kind, count in sorted(mapped_types.items())})
    return SceneSpec(meshes, scene.helpers, textures, mappings), counts, excluded
