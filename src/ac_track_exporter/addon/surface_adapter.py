"""Track-specific visual surface variations, preserving collision geometry."""
import math
import random

import bpy
import numpy as np

from . import impostors as imp


def tinted(source: bpy.types.Image, name: str, scale, bias=0.0, variation=0.0,
           size: int | None = None) -> bpy.types.Image:
    """Packed copy of ``source`` with per-channel scale and bias (numpy: 2k textures in < 1 s).

    ``size``: optional smaller square size (far-field materials do not need 2k).
    """
    width, height = source.size
    px = np.empty(width * height * 4, dtype=np.float32)
    source.pixels.foreach_get(px)
    px = px.reshape(height, width, 4)
    light = 0.0
    if variation:
        x = np.arange(width)[None, :] / width
        y = np.arange(height)[:, None] / height
        light = (variation * np.sin(math.tau * x) * np.cos(math.tau * y))[..., None]
    px[..., :3] = np.clip(px[..., :3] * np.asarray(scale, np.float32) + bias + light, 0.0, 1.0)
    image = bpy.data.images.new(name, width=width, height=height)
    image.pixels.foreach_set(px.ravel())
    if size is not None and size < width:
        image.scale(size, size)
    image.pack()
    return image


def vary_surfaces(road_face_stations: list[float] | None = None) -> dict[str, int]:
    """``road_face_stations``: arc length (m) of every 1ROAD_main face, in face order."""
    road = bpy.data.objects["1ROAD_main"].data
    ground = bpy.data.objects["3GRASS_terrain"].data
    # Long, road-aligned asphalt textures (16 m repeat) if prepared; else the old 3 m tile.
    long_road = (imp.SURFACES / "road_village.png").is_file()

    def variant(original, name, scale, bias, variation=0.0, image=None):
        mat = original.copy()
        mat.name = name
        tex = next(node for node in mat.node_tree.nodes if node.type == "TEX_IMAGE")
        tex.image = image if image is not None else tinted(tex.image, name + ".png", scale, bias, variation)
        return mat

    if long_road:
        # The texture already carries its own large-scale variation: no sine overlay.
        fresh = variant(road.materials[0],"mat_road_resurfaced",(.60,.61,.63),.0)
        pale = variant(road.materials[0],"mat_road_weathered",(1.04,1.02,.97),.03)
        lane = variant(road.materials[0],"mat_road_village",(1,1,1),0,
                       image=imp.load_image("road_village.png", imp.SURFACES))
        base = next(n for n in road.materials[0].node_tree.nodes if n.type == "TEX_IMAGE").image
        provincial = variant(road.materials[0],"mat_road_provincial",(1,1,1),0,image=base)
    else:
        fresh = variant(road.materials[0],"mat_road_resurfaced",(.53,.56,.58),.011,.012)
        pale = variant(road.materials[0],"mat_road_weathered",(.91,.88,.81),.043,.014)
        # Street View survey 2026-12-04 (docs/references/street-view-full-route.md):
        # village lanes and Via Bisano are dark, worn and patched; the SP35 and
        # Via della Torre are a lighter, even grey.
        lane = variant(road.materials[0],"mat_road_village",(.70,.70,.72),-.004,.03)
        provincial = variant(road.materials[0],"mat_road_provincial",(1.12,1.12,1.10),.022,.006)
    for mat in (fresh, pale, lane, provincial):
        road.materials.append(mat)

    def zone(station):
        if station < 150 or 3050 <= station < 4950:
            return 3
        if 2260 <= station < 3050:
            return 2
        if 6400 <= station < 6790:
            return 1
        return 4

    for face in road.polygons:
        station = road_face_stations[face.index] if road_face_stations else face.index*2
        face.material_index = zone(station)

    dry = variant(ground.materials[0],"mat_grass_dry",(.96,.88,.76),.016,.016)
    slope = variant(ground.materials[0],"mat_grass_uplands",(.70,.77,.71),.026,.018)
    ground.materials.append(dry)
    ground.materials.append(slope)
    for face in ground.polygons:
        x,y,z = face.center
        broad = math.sin(x/155.0)+math.cos(y/205.0)+.5*math.sin((y-x)/113)
        if z > 265 + 22*broad:
            face.material_index = 2
        elif broad > .75:
            face.material_index = 1

    # Short repairs follow existing quads, with no change to physical road surfaces.
    rng = random.Random(711)
    verts,faces,uvs = [],[],[]
    road_uv = road.uv_layers.active.data
    for i in range(20,len(road.polygons)-3,11):
        worn = zone(i*2) == 3
        if rng.random() > (.62 if worn else .2):
            continue
        a = rng.uniform(.12,.67)
        b = a+rng.uniform(.09,.20)
        for j in range(i,i+rng.choice((1,2,3))):
            poly = road.polygons[j]
            p,q,r,s = (road.vertices[k].co for k in poly.vertices)
            # the strip's loops carry u 0..1 across and v along the road
            v0, v1 = road_uv[poly.loop_start].uv[1], road_uv[poly.loop_start + 3].uv[1]
            idx = len(verts)
            for x,y,t in ((p,q,a),(p,q,b),(s,r,b),(s,r,a)):
                v = x.lerp(y,t)
                v.z += .011
                verts.append(tuple(v))
            faces.append((idx,idx+1,idx+2,idx+3))
            if long_road:
                uvs.extend(((a, v0), (b, v0), (b, v1), (a, v1)))
            else:
                uvs.extend((verts[k][0]/3,verts[k][1]/3) for k in faces[-1])
    patch = bpy.data.meshes.new("SCENERY_asphalt_repairs")
    patch.from_pydata(verts,[],faces)
    uv = patch.uv_layers.new(name="UVMap")
    for item, coord in zip(uv.data,uvs,strict=True):
        item.uv = coord
    patch.materials.append(fresh)
    obj = bpy.data.objects.new(patch.name,patch)
    bpy.context.scene.collection.objects.link(obj)
    return {"asphalt_types":5,"terrain_types":3,"repair_quads":len(faces)}
