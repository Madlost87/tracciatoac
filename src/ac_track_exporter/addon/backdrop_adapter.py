"""Low triangle-count woodland and agricultural parcels for the valley backdrop."""
import math
import random
from collections import defaultdict

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def green_backdrop(points, nearest) -> dict[str, int]:
    ground = bpy.data.objects["3GRASS_terrain"].data
    terrain = BVHTree.FromPolygons([v.co for v in ground.vertices],
                                  [tuple(f.vertices) for f in ground.polygons], all_triangles=True)
    rng = random.Random(261204)
    woods = defaultdict(list)

    def home(x, y):
        return math.floor(x/180), math.floor(y/180)

    def forest_at(x, y):
        i,j = home(x,y)
        return any((x-a)**2+(y-b)**2 < r*r
                   for dx in (-1,0,1) for dy in (-1,0,1) for a,b,r in woods[i+dx,j+dy])

    for i in range(45,len(points)-50,43):
        x,y,_ = points[i]
        a,b = points[i-1],points[i+1]
        heading = math.atan2(b[1]-a[1],b[0]-a[0])
        for side in (-1,1):
            for depth in (110,260,470,740):
                if rng.random() < .19:
                    continue
                lateral = side*(depth+rng.uniform(-25,25))
                cx,cy = x-math.sin(heading)*lateral,y+math.cos(heading)*lateral
                r = rng.uniform(34,78)
                cell = home(cx,cy)
                if any(math.hypot(cx-u,cy-v)<36 for u,v,_ in woods[cell]):
                    continue
                woods[cell].append((cx,cy,r))

    templates = [("woodland",(.23,.29,.12),False),
                 ("meadow",(.31,.36,.15),False),
                 ("field_light",(.34,.40,.16),True),
                 ("field_dark",(.27,.34,.125),True)]
    ids = []
    for label, base, rows in templates:
        mat = ground.materials[0].copy()
        mat.name = "mat_backdrop_"+label
        image = bpy.data.images.new(label+"_backdrop.png",width=128,height=128)
        pixels = []
        for y in range(128):
            for x in range(128):
                grain = rng.uniform(-.025,.025)
                pattern = .023*math.sin(x*math.tau/32)+.012*math.cos(y*math.tau/64)
                if rows:
                    pattern += .037*math.cos(math.tau*x/16)
                pixels.extend([max(0,c+grain+pattern) for c in base]+[1])
        image.pixels.foreach_set(pixels)
        image.pack()
        next(n for n in mat.node_tree.nodes if n.type=="TEX_IMAGE").image = image
        ground.materials.append(mat)
        ids.append(len(ground.materials)-1)

    parcels = {}
    uv = ground.uv_layers.active.data
    field_faces = 0
    for polygon in ground.polygons:
        x,y,z = polygon.center
        if nearest(x,y,45)[0] < 48:
            continue
        if forest_at(x,y):
            polygon.material_index = ids[0]
            continue
        # The folded grid follows diagonal field boundaries, with a different crop per parcel.
        u,v = .91*x+.414*y, -.414*x+.91*y
        grid = (math.floor(u/95),math.floor(v/77))
        if grid not in parcels:
            parcels[grid] = rng.randrange(3), rng.choice((-.34,0,.29,.72,1.1))
        kind,angle = parcels[grid]
        polygon.material_index = ids[kind+1]
        if kind:
            field_faces += 1
            for loop in polygon.loop_indices:
                px,py,_ = ground.vertices[ground.loops[loop].vertex_index].co
                uv[loop].uv = ((px*math.cos(angle)+py*math.sin(angle))/38,
                               (-px*math.sin(angle)+py*math.cos(angle))/38)

    # Keep forest billboards out of photographed/mapped vineyard rows.
    vine_mesh = bpy.data.objects.get("CONTEXT_vines")
    vineyard_cells = set()
    if vine_mesh is not None:
        for v in vine_mesh.data.vertices:
            ix,iy = math.floor(v.co.x/6),math.floor(v.co.y/6)
            vineyard_cells.update((ix+dx,iy+dy) for dx in (-1,0,1) for dy in (-1,0,1))

    count = 0
    clumps = list(c for bucket in woods.values() for c in bucket)
    for species in range(3):
        mat = bpy.data.materials.get(f"mat_tree_cutout_{species}")
        if mat is None:
            continue
        vertices,faces,coords = [],[],[]
        for cx,cy,r in clumps[species::3]:
            # ~one tree per 200 m2 (was ~one per 800 m2, which read as scattered trees, not a
            # wood); taller towards the middle of the wood.
            for _ in range(round(r*.7)):
                angle = rng.uniform(0,math.tau)
                distance = math.sqrt(rng.random())*r*.95
                x,y = cx+math.cos(angle)*distance,cy+math.sin(angle)*distance
                if (math.floor(x/6),math.floor(y/6)) in vineyard_cells or nearest(x,y,65)[0] < 68:
                    continue
                hit,_,_,_ = terrain.ray_cast(Vector((x,y,10000)),Vector((0,0,-1)),20000)
                if hit is None:
                    continue
                h = rng.uniform(7,13.5)*(1.12-.25*distance/r)
                for orientation in (angle,angle+math.pi/2):
                    dx,dy = math.cos(orientation)*h*.38,math.sin(orientation)*h*.38
                    index = len(vertices)
                    vertices.extend([(x-dx,y-dy,hit.z-.4),(x+dx,y+dy,hit.z-.4),
                                     (x+dx,y+dy,hit.z+h),(x-dx,y-dy,hit.z+h)])
                    uv_card = ((0,0),(1,0),(1,1),(0,1))
                    for order in ((0,1,2,3),(3,2,1,0)):
                        faces.append(tuple(index+i for i in order))
                        coords.extend(uv_card[i] for i in order)
                count += 1
        mesh = bpy.data.meshes.new(f"SCENERY_valley_woodland_{species}")
        mesh.from_pydata(vertices,[],faces)
        layer = mesh.uv_layers.new(name="UVMap")
        for loop,co in zip(layer.data,coords,strict=True):
            loop.uv = co
        mesh.materials.append(mat)
        obj = bpy.data.objects.new(mesh.name,mesh)
        bpy.context.scene.collection.objects.link(obj)
    return {"groves": len(clumps), "backdrop_trees": count, "field_faces": field_faces}
