"""Place survey-backed guardrail modules along the verge."""
from __future__ import annotations

import bisect
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from ..core.model import Vec3
from ..geo.road_builder import _frames


def place_guardrails(source: Path, points: list[Vec3], widths: tuple[float, ...]) -> dict[str, int]:
    layout = source / "guardrails.json"
    if not layout.is_file():
        return {}
    segments = json.loads(layout.read_text(encoding="utf-8"))
    # Further segments located on Street View (docs/references/street-view-full-route.md).
    extra = next((p / "assets" / "mizzole-guardrails-streetview.json" for p in Path(__file__).resolve().parents
                  if (p / "assets" / "mizzole-guardrails-streetview.json").is_file()), None)
    if extra is not None:
        segments += json.loads(extra.read_text(encoding="utf-8"))
    frames = _frames(points, False)
    arc = [0.0]
    for a, b in zip(points, points[1:], strict=False):
        arc.append(arc[-1] + math.dist(a[:2], b[:2]))
    ground = bpy.data.objects["3GRASS_terrain"].data
    terrain = BVHTree.FromPolygons([v.co for v in ground.vertices],
                                  [tuple(p.vertices) for p in ground.polygons], all_triangles=True)

    def edge(station: float, side: int) -> Vector:
        i = min(len(arc)-2, max(0, bisect.bisect_right(arc, station)-1))
        t = (station-arc[i])/(arc[i+1]-arc[i])
        offsets = [
            Vector((p[0]+n[0]*side*(w/2+.92), p[1]+n[1]*side*(w/2+.92), p[2]))
            for p,(_,n),w in zip(points[i:i+2],frames[i:i+2],widths[i:i+2],strict=True)
        ]
        return offsets[0].lerp(offsets[1],t)

    names = sorted({row["profile"] for row in segments})
    with bpy.data.libraries.load(str(source/"moduli-bordo-strada.blend"), link=False) as (available, assets):
        if any(name not in available.objects for name in names):
            raise ValueError("Guardrail library is missing a requested profile")
        assets.objects = list(names)
    profiles = {name: obj.data for name,obj in zip(names,assets.objects,strict=True)}

    # Reuse an existing packed image node material and provide a neutral steel albedo.
    steel = bpy.data.materials["mat_post_white"].copy()
    steel.name = "mat_guardrail_steel"
    image = bpy.data.images.new("guardrail_steel.png", width=4, height=4)
    image.pixels[:] = [.43,.46,.48,1]*16
    image.pack()
    for node in steel.node_tree.nodes:
        if node.type == "TEX_IMAGE":
            node.image = image
    modules = 0
    for segment_index, row in enumerate(segments):
        start,end = float(row["start_m"]),float(row["end_m"])
        if not (0 <= start < end <= arc[-1]) or row["side"] not in ("left","right"):
            raise ValueError("Invalid surveyed guardrail segment")
        side = 1 if row["side"] == "left" else -1
        profile = profiles[row["profile"]]
        vertices = []
        faces = []
        parts = math.ceil((end-start)/2)
        step = (end-start)/parts
        for module in range(parts):
            a,b = edge(start+module*step,side),edge(start+(module+1)*step,side)
            delta = b-a
            outward = Vector((-delta.y,delta.x,0)).normalized()*side
            first = len(vertices)
            for vertex in profile.vertices:
                x,y,z = vertex.co
                p = a.lerp(b,x/2)+outward*y
                hit,_,_,_ = terrain.ray_cast(Vector((p.x,p.y,10000)), Vector((0,0,-1)),20000)
                if hit is None:
                    raise ValueError("Surveyed guardrail falls outside the terrain")
                vertices.append((p.x,p.y,hit.z+z))
            faces.extend(tuple(first+i for i in polygon.vertices) for polygon in profile.polygons)
            modules += 1
        name = f"SCENERY_surveyed_guardrail_{segment_index+1}"
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(vertices,[],faces)
        mesh.uv_layers.new(name="UVMap")
        mesh.materials.append(steel)
        obj = bpy.data.objects.new(name,mesh)
        bpy.context.scene.collection.objects.link(obj)
    return {"segments": len(segments), "modules": modules}


# Dry-stone walls seen in Street View (apr 2026 / aug 2024), see
# docs/references/street-view-full-route.md: (start m, end m, side +1 left / -1 right,
# height m, gap from the carriageway edge m).
DRYSTONE_WALLS = (
    (1298.0, 1360.0, -1, 1.8, 0.7),   # retaining wall after the SP35 hairpin guardrail, ivy, chevron
    (1650.0, 1760.0, 1, 0.9, 3.5),    # olive terrace wall up the bank
    (3095.0, 3290.0, 1, 1.4, 0.4),    # Via Bisano: tall retaining wall at the edge (lower at 3250)
    (4870.0, 4960.0, -1, 1.0, 1.2),   # Pian di Castagne, along the houses
    (7250.0, 7330.0, 1, 1.15, 0.5),   # Castagne, by the square
)
DRYSTONE_THICKNESS_M = 0.5


def drystone_walls(points: list[Vec3], widths: tuple[float, ...]) -> dict[str, int]:
    """Low-poly stone walls (photo texture, 2 m repeat) at the surveyed places.

    Named ``SCENERY_drystone_wall_*``: collision_adapter gives them an invisible wall,
    vegetation_adapter keeps grass out of them.
    """
    from . import impostors as imp

    if not (imp.SURFACES / "drystone_wall.png").is_file():
        return {}
    frames = _frames(points, False)
    arc = [0.0]
    for a, b in zip(points, points[1:], strict=False):
        arc.append(arc[-1] + math.dist(a[:2], b[:2]))
    ground_verts: list[Vector] = []
    ground_faces: list[tuple[int, ...]] = []
    for name in ("3GRASS_terrain", "1GRASS_verge_L", "2GRASS_verge_R", "1ROAD_main"):
        obj = bpy.data.objects.get(name)
        if obj is None:
            continue
        offset = len(ground_verts)
        ground_verts.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        ground_faces.extend(tuple(offset + i for i in p.vertices) for p in obj.data.polygons)
    ground = BVHTree.FromPolygons(ground_verts, ground_faces)
    solids = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name.startswith(
        ("CONTEXT_buildings", "CONTEXT_facades", "SCENERY_START_", "SCENERY_FINISH_", "SCENERY_Mizzole_"))]
    solid_verts: list[Vector] = []
    solid_faces: list[tuple[int, ...]] = []
    for obj in solids:
        offset = len(solid_verts)
        solid_verts.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        solid_faces.extend(tuple(offset + i for i in p.vertices) for p in obj.data.polygons)
    solid = BVHTree.FromPolygons(solid_verts, solid_faces) if solid_faces else None

    mat = bpy.data.materials["mat_grass"].copy()
    mat.name = "mat_drystone_wall"
    node = next(n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE")
    node.image = imp.load_image("drystone_wall.png", imp.SURFACES)
    node.interpolation = "Linear"
    walls = segments = 0
    for n, (s0, s1, side, height, gap) in enumerate(DRYSTONE_WALLS):
        verts: list[tuple[float, float, float]] = []
        faces: list[tuple[int, ...]] = []
        uvs: list[tuple[float, float]] = []
        prev: tuple[int, ...] | None = None
        caps: list[tuple[int, ...]] = []
        i0 = bisect.bisect_left(arc, s0)
        i1 = min(len(points) - 1, bisect.bisect_left(arc, s1))
        for i in range(i0, i1 + 1):
            p, (_, nrm) = points[i], frames[i]
            ring = []
            for depth in (0.0, DRYSTONE_THICKNESS_M):
                d = side * (widths[i] / 2 + gap + depth)
                x, y = p[0] + nrm[0] * d, p[1] + nrm[1] * d
                hit = ground.ray_cast(Vector((x, y, p[2] + 200)), Vector((0, 0, -1)), 400)[0]
                ring.append((x, y, hit.z if hit is not None else p[2]))
            near = ring[0]
            if solid is not None and solid.find_nearest(Vector((near[0], near[1], near[2] + 0.5)), 0.8)[0] is not None:
                if prev is not None:
                    caps.append(prev)
                prev = None  # a house or an event structure stands here: leave a gap
                continue
            top = max(ring[0][2], ring[1][2]) + height * (1 + 0.05 * math.sin(arc[i] * 1.7))
            base = len(verts)
            (fx, fy, fz), (bx, by, bz) = ring
            verts.extend([(fx, fy, fz - 0.35), (fx, fy, top), (bx, by, top), (bx, by, bz - 0.35)])
            u = arc[i] / 2.0
            uvs.extend([(u, (fz - 0.35) / 2.0), (u, top / 2.0), (u, top / 2.0 + 0.25), (u, (bz - 0.35) / 2.0)])
            if prev is not None:
                a = prev
                for k in range(3):  # road face, top, back face
                    faces.append((a[k], base + k, base + k + 1, a[k + 1]))
                    segments += 1
            else:
                caps.append(tuple(range(base, base + 4)))
            prev = tuple(range(base, base + 4))
        if prev is not None:
            caps.append(prev)
        if not faces:
            continue
        faces.extend(f for cap in caps for f in (cap, cap[::-1]))  # end caps, both sides
        mesh = bpy.data.meshes.new(f"SCENERY_drystone_wall_{n + 1}")
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        layer = mesh.uv_layers.new(name="UVMap")
        for poly in mesh.polygons:
            for loop in poly.loop_indices:
                layer.data[loop].uv = uvs[mesh.loops[loop].vertex_index]
        # The first face is a road face: its normal must point back towards the road.
        first = mesh.polygons[0]
        i_mid = bisect.bisect_left(arc, (s0 + s1) / 2)
        to_road = Vector((-frames[i_mid][1][0] * side, -frames[i_mid][1][1] * side, 0))
        if first.normal.dot(to_road) < 0:
            mesh.flip_normals()
        mesh.materials.append(mat)
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        walls += 1
    return {"walls": walls, "wall_quads": segments}


def add_distant_props(scene, points, widths, nearest):
    """Small static field props and a span of roadside overhead lines."""
    from ..scenespec import SceneSpec, SpecMesh
    from .scenery_adapter import _texture

    ground = next(m for m in scene.meshes if m.name == "3GRASS_terrain")
    terrain = BVHTree.FromPolygons(ground.positions, ground.faces, all_triangles=True)
    frames = _frames(points, False)
    batches = {key: ([], []) for key in ("tractor_red","rubber","pole","wire")}

    def height(x, y):
        hit,_,_,_ = terrain.ray_cast(Vector((x,y,10000)),Vector((0,0,-1)),20000)
        return hit.z if hit is not None else None

    def append(key, vertices, faces):
        verts, polygons = batches[key]
        i = len(verts)
        verts.extend(vertices)
        polygons.extend(tuple(i+j for j in face) for face in faces)

    def box(key, center, size):
        x,y,z = center
        dx,dy,dz = (n/2 for n in size)
        append(key, [(x+a*dx,y+b*dy,z+c*dz) for a,b,c in
                     [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]],
               [(0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)])

    tractor_count = 0
    for sample, offset in ((995,-24),(1980,-19)):
        x,y,_ = points[sample]
        _,(nx,ny) = frames[sample]
        x,y = x+nx*offset,y+ny*offset
        z = height(x,y)
        distance,_,i = nearest(x,y,40)
        if z is None or distance < widths[i]/2+10:
            continue
        box("tractor_red",(x,y,z+.88),(1.6,2.7,.45))
        box("tractor_red",(x,y+.8,z+1.23),(1.12,1.3,.51))
        box("rubber",(x,y-.45,z+1.54),(1.15,.85,1.02))
        box("tractor_red",(x,y-.45,z+2.10),(1.37,1.02,.12))
        for lateral in (-.79,.79):
            for along,radius in ((-.85,.62),(.96,.41)):
                wheel = [(x+lateral+side*.17,y+along+radius*math.cos(j*math.tau/8),
                          z+radius+radius*math.sin(j*math.tau/8)) for side in (-1,1) for j in range(8)]
                append("rubber",wheel,[tuple(range(7,-1,-1)),tuple(range(8,16))]
                       +[(j,(j+1)%8,(j+1)%8+8,j+8) for j in range(8)])
        tractor_count += 1

    poles = []
    for sample in (951,974,997,1021,1045):
        x,y,_ = points[sample]
        _,(nx,ny) = frames[sample]
        offset = widths[sample]/2+2.2
        x,y = x+nx*offset,y+ny*offset
        z = height(x,y)
        d,_,i = nearest(x,y,15)
        if z is None or d < widths[i]/2+1.8:
            continue
        box("pole",(x,y,z+3.45),(.16,.16,7.1))
        box("pole",(x,y,z+6.85),(1.18,.13,.09))
        poles.append((x,y,z+6.9))
    for a,b in zip(poles,poles[1:],strict=False):
        if math.dist(a[:2],b[:2]) > 75:
            continue
        for offset in (-.42,.42):
            cable = [((1-t)*a[0]+t*b[0]+offset,(1-t)*a[1]+t*b[1],
                      (1-t)*a[2]+t*b[2]-2.2*t*(1-t)) for t in (0,.25,.5,.75,1)]
            for p,q in zip(cable,cable[1:],strict=False):
                append("wire",[p,q,(q[0],q[1],q[2]-.028),(p[0],p[1],p[2]-.028)],[(0,1,2,3),(3,2,1,0)])

    from ..track.images import encode_png_rgba

    atlas = encode_png_rgba(64, 32, [
        (231,230,217,255) if abs(25-abs(y-16)*.93-x)<5 or abs(49-abs(y-16)*.93-x)<5
        else (30,32,31,255)
        for y in range(32) for x in range(64)
    ])
    sign_vertices = []
    sign_faces = []
    signs = 0
    for sample, side, is_curve in ((755,1,True),(764,1,True),(2759,1,False)):
        tangent, normal = frames[sample]
        direction = Vector((*tangent,0))
        left = Vector((*normal,0))
        center = Vector(points[sample])+left*side*(widths[sample]/2+1.32)
        z = height(center.x,center.y)
        if z is None:
            continue
        center.z = z+1.25
        width = 1.15 if is_curve else 1.8
        sign_height = .47 if is_curve else 1.25
        for sign_side in (-1,1):
            pole = center+left*width*.34*sign_side
            box("pole",(pole.x,pole.y,z+.74),(.065,.065,1.56))
        signs += 1
        if not is_curve:
            box("pole",tuple(center+direction*.10),(1.6,.18,sign_height))
            continue
        first = len(sign_vertices)
        sign_vertices.extend(tuple(center+left*a*width/2+Vector((0,0,b*sign_height/2)))
                             for a,b in ((1,-1),(-1,-1),(-1,1),(1,1)))
        sign_faces.append((first,first+1,first+2,first+3))

    cypresses = 0
    for sample,offset in ((3280,-2.8),(3285,-3.15)):
        _,(nx,ny) = frames[sample]
        x,y,_ = points[sample]
        lateral = offset-widths[sample]/2
        x,y = x+nx*lateral,y+ny*lateral
        z = height(x,y)
        d,_,i = nearest(x,y,15)
        if z is None or d < widths[i]/2+1.45:
            continue
        box("pole",(x,y,z+.9),(.14,.14,1.8))
        rings = [(0.8,.22),(1.45,.58),(3.45,.54),(5.15,.33),(5.8,.05)]
        verts = [(x+r*math.cos(j*math.tau/7),y+r*math.sin(j*math.tau/7),z+h)
                 for h,r in rings for j in range(7)]
        faces = [(i*7+j,i*7+(j+1)%7,(i+1)*7+(j+1)%7,(i+1)*7+j)
                 for i in range(len(rings)-1) for j in range(7)]
        if "cypress" not in batches:
            batches["cypress"] = ([],[])
        append("cypress",verts,faces)
        cypresses += 1
    textures = dict(scene.textures)
    mappings = dict(scene.material_textures)
    meshes = list(scene.meshes)
    if sign_faces:
        textures["curve_chevron.png"] = atlas
        mappings["mat_curve_chevron"] = "curve_chevron.png"
        meshes.append(SpecMesh("SCENERY_curve_chevrons","mat_curve_chevron",sign_vertices,sign_faces,
                               [((0,0),(1,0),(1,1),(0,1)) for _ in sign_faces]))
    for key,color in (("tractor_red",(120,45,33)),("rubber",(35,36,32)),
                      ("pole",(114,108,93)),("wire",(47,45,42)),("cypress",(49,67,33))):
        verts,faces = batches.get(key,([],[]))
        if faces:
            tex,mat = key+".png","mat_"+key
            textures[tex] = _texture(color,307)
            mappings[mat] = tex
            meshes.append(SpecMesh("SCENERY_"+key,mat,verts,faces,
                                   [tuple((verts[i][0]/2,verts[i][2]/2) for i in face) for face in faces]))
    return SceneSpec(meshes,scene.helpers,textures,mappings), {
        "tractors": tractor_count, "poles": len(poles), "signs": signs, "cypresses": cypresses,
        "wire_spans": len(batches["wire"][1])//8,
    }
