"""Original lightweight hill-climb start and finish furniture (Blender space)."""

from __future__ import annotations

import math

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from ..core.model import Vec3


def build_event(points: list[Vec3], widths: tuple[float, ...]) -> dict[str, float]:
    """Place visible gates exactly on timing helpers; local +Y faces travel."""
    scene = bpy.context.scene
    ground = bpy.data.objects['3GRASS_terrain']
    bvh = BVHTree.FromPolygons([v.co for v in ground.data.vertices],
                               [tuple(p.vertices) for p in ground.data.polygons])
    road = bpy.data.objects['1ROAD_main']
    road_bvh = BVHTree.FromPolygons([v.co for v in road.data.vertices],
                                   [tuple(p.vertices) for p in road.data.polygons])
    white = bpy.data.materials['mat_post_white']
    black = bpy.data.materials['mat_post_black']
    red = white.copy()
    red.name = 'mat_event_red'
    # Use an original small packed texture, compatible with the KN5 exporter.
    image = bpy.data.images.new('event_red.png', width=2, height=2)
    image.pixels[:] = [0.55, 0.035, 0.025, 1.0] * 4
    image.pack()
    for node in red.node_tree.nodes:
        if node.type == 'TEX_IMAGE':
            node.image = image

    def mesh(name: str, vertices: list[Vec3], faces: list[tuple[int, ...]], material: bpy.types.Material) -> None:
        data = bpy.data.meshes.new(name)
        # Lateral-left / forward / up is left-handed: reverse to keep outward normals.
        data.from_pydata(vertices, [], [tuple(reversed(f)) for f in faces])
        uv = data.uv_layers.new(name='UVMap')
        for loop in uv.data:
            loop.uv = (0.5, 0.5)
        data.materials.append(material)
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)

    # Approximate street frontage at the panorama, measured in the local driving frame.
    origin = Vector(points[1])
    forward = Vector(points[3])-Vector(points[0])
    forward.z = 0
    forward.normalize()
    left_axis = Vector((-forward.y, forward.x, 0))

    def landmark_box(name, lateral, along, height, depth, width, tall, material):
        center = origin + lateral*left_axis + along*forward + Vector((0,0,height))
        vertices = [tuple(center + a*depth/2*left_axis + b*width/2*forward + Vector((0,0,c*tall/2)))
                    for a,b,c in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
                                  (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
        mesh("SCENERY_Mizzole_"+name, vertices, [(0,3,2,1),(0,1,5,4),(1,2,6,5),
             (2,3,7,6),(3,0,4,7),(4,5,6,7)],material)

    edge = widths[1]/2+1.3
    landmark_box("bar_front", -edge-1.6, 1, 1.65, 3.2, 8, 3.7, white)
    for n,along in enumerate((-1.4,2.4)):
        landmark_box(f"bar_glass_{n}", -edge+.03, along,1.24,.05,2.4,2.48,black)
    landmark_box("bar_sign", -edge+.05,2.4,2.89,.1,3.0,.62,black)
    curve=bpy.data.curves.new("Bar Sport lettering","FONT")
    curve.body="BAR SPORT"
    curve.align_x="CENTER"
    curve.align_y="CENTER"
    curve.size=.39
    obj=bpy.data.objects.new("SCENERY_Mizzole_bar_sport",curve)
    scene.collection.objects.link(obj)
    obj.location=origin+(-edge+.12)*left_axis+2.4*forward+Vector((0,0,2.89))
    obj.rotation_euler=left_axis.to_track_quat("Z","Y").to_euler()
    curve.materials.append(white)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    bpy.ops.object.convert(target="MESH")
    if not obj.data.uv_layers:
        obj.data.uv_layers.new(name="UVMap")
    landmark_box("courtyard_wall",edge,3,.44,.28,10,1.1,white)
    timber=bpy.data.materials["mat_bark"]
    for n in range(25):
        landmark_box(f"courtyard_picket_{n}",edge,-1.8+n*.4,1.26,.08,.09,.66,timber)
    landmark_box("courtyard_rail",edge,3,1.45,.09,10,.08,timber)
    tree_pos=origin+(edge+2.4)*left_axis+2*forward
    bpy.ops.mesh.primitive_cylinder_add(vertices=8,radius=.32,depth=5.8,location=tree_pos+Vector((0,0,2.8)))
    bpy.context.object.name="SCENERY_Mizzole_shade_trunk"
    bpy.context.object.data.materials.append(timber)
    for n,(x,y,z,r) in enumerate([(0,0,6.6,3.2),(1,1.8,6,2.6),(1,-2,6.2,2.8)]):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=tree_pos+x*left_axis+y*forward+Vector((0,0,z)))
        crown=bpy.context.object
        crown.name=f"SCENERY_trees_Mizzole_shade_{n}"
        crown.scale=(r,r*1.12,r*.82)
        crown.data.materials.append(bpy.data.materials["mat_leaves"])
        if not crown.data.uv_layers:
            crown.data.uv_layers.new(name="UVMap")

    def gate(kind: str, helper: str) -> float:
        left, right = (bpy.data.objects[f'{helper}_{s}'].location for s in ('L', 'R'))
        center = (left + right) / 2
        center.z -= 0.4
        index = min(range(len(points)), key=lambda i: (Vector(points[i]) - center).length_squared)
        direction = Vector(points[min(index + 1, len(points) - 1)]) - Vector(points[max(0, index - 1)])
        direction.z = 0
        direction.normalize()
        normal = Vector((-direction.y, direction.x, 0))
        half = widths[index] / 2

        def world(x: float, y: float, z: float) -> Vec3:
            p = center + normal * x + direction * y + Vector((0, 0, z))
            return tuple(p)

        def box(label: str, x: float, y: float, z: float, sx: float, sy: float, sz: float,
                material: bpy.types.Material) -> None:
            vertices = [world(x + a * sx / 2, y + b * sy / 2, z + c * sz / 2)
                        for a, b, c in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
                                        (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
            mesh(f'SCENERY_{kind}_{label}', vertices,
                 [(0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)], material)

        # Painted checker strip follows each road-edge height, avoiding z fighting.
        for row in range(2):
            for col in range(12):
                x0, x1 = -half + widths[index] * col / 12, -half + widths[index] * (col + 1) / 12
                vertices = []
                for x, y in [(x0,row*.3),(x1,row*.3),(x1,(row+1)*.3),(x0,(row+1)*.3)]:
                    p = Vector(world(x,y,0.012))
                    # Interpolate centerline slope for the 60 cm marking length.
                    a, b = Vector(points[index-1]), Vector(points[index+1])
                    p.z += y * (b.z-a.z) / max((b-a).xy.length, .01)
                    vertices.append(tuple(p))
                mesh(f'SCENERY_{kind}_checker_{row}_{col}', vertices, [(0,1,2,3)],
                     white if (row+col)%2 == 0 else black)
        for side in (-1, 1):
            x = side * (half + 1.1)
            p = Vector(world(x,0,0))
            hit, _, _, _ = bvh.ray_cast(Vector((p.x,p.y,10000)), Vector((0,0,-1)), 20000)
            base = hit.z - center.z if hit else -0.5
            box(f'pillar_{side}', x, 0, (base+5.8)/2, .18,.18,5.8-base, black)
            for j in range(4):
                y = j*2.7 + 2
                q = Vector(world(side*(half+.95),y,0))
                hit, _, _, _ = bvh.ray_cast(Vector((q.x,q.y,10000)), Vector((0,0,-1)), 20000)
                z = hit.z-center.z if hit else base
                box(f'barrier_{side}_{j}',side*(half+.95),y,z+.48,.18,2.4,.85,white if j%2 else red)
        box('banner',0,0,5.15,widths[index]+2.4,.12,1.0,white)
        # Text front faces approaching drivers. Convert to mesh before export.
        curve = bpy.data.curves.new(f'{kind}_lettering', 'FONT')
        curve.body = kind
        curve.align_x = 'CENTER'
        curve.align_y = 'CENTER'
        curve.size = .72
        curve.extrude = .002
        text = bpy.data.objects.new(f'SCENERY_{kind}_lettering',curve)
        scene.collection.objects.link(text)
        text.location = world(0,-.071,5.15)
        text.rotation_euler = (-direction).to_track_quat('Z','Y').to_euler()
        text.data.materials.append(black)
        bpy.ops.object.select_all(action='DESELECT')
        text.select_set(True)
        bpy.context.view_layer.objects.active = text
        bpy.ops.object.convert(target='MESH')
        if not text.data.uv_layers:
            text.data.uv_layers.new(name='UVMap')
        if kind == 'START':
            arrow = []
            for x,y in [(-.12,-8),(.12,-8),(.12,-5),(.6,-5),(0,-3.8),(-.6,-5),(-.12,-5)]:
                p = Vector(world(x,y,0))
                hit,_,_,_ = road_bvh.ray_cast(Vector((p.x,p.y,10000)),Vector((0,0,-1)),20000)
                if hit is None:
                    raise ValueError('Start direction arrow lies outside the road')
                arrow.append((p.x,p.y,hit.z+.014))
            mesh('SCENERY_START_direction_arrow',
                 arrow, [(0,1,2,3,4,5,6)],white)
            x = half + .75
            box('signal',x,-1,2.3,.42,.3,1.1,black)
            for j in range(3):
                box(f'red_light_{j}',x,-1.16,2.0+j*.3,.22,.025,.18,red)
        return math.degrees(math.atan2(direction.x,direction.y)) % 360

    return {'start_bearing_deg': gate('START','AC_AB_START'),
            'finish_bearing_deg': gate('FINISH','AC_AB_FINISH'), 'banner_clearance_m': 4.65}
