"""Small original vegetation meshes, planted on the actual stitched terrain."""

from __future__ import annotations

import math
import random
from collections.abc import Callable

from mathutils import Vector
from mathutils.bvhtree import BVHTree

from ..core.model import Vec3
from ..scenespec import SceneSpec, SpecMesh
from ..track.images import encode_png_rgba

_P = (1 + math.sqrt(5)) / 2
_ICO = [(-1, _P, 0), (1, _P, 0), (-1, -_P, 0), (1, -_P, 0), (0, -1, _P), (0, 1, _P),
        (0, -1, -_P), (0, 1, -_P), (_P, 0, -1), (_P, 0, 1), (-_P, 0, -1), (-_P, 0, 1)]
_FACES = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4),
          (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8),
          (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
_NORM = math.sqrt(1 + _P * _P)


def _rounded_crown() -> tuple[list[Vec3], list[tuple[int, int, int]]]:
    vertices = [tuple(c / _NORM for c in p) for p in _ICO]
    faces = []
    cache: dict[tuple[int, int], int] = {}

    def midpoint(a: int, b: int) -> int:
        key = (min(a,b), max(a,b))
        if key not in cache:
            p = tuple(vertices[a][j]+vertices[b][j] for j in range(3))
            length = math.sqrt(sum(c*c for c in p))
            cache[key] = len(vertices)
            vertices.append(tuple(c/length for c in p))
        return cache[key]

    for a,b,c in _FACES:
        ab,bc,ca = midpoint(a,b),midpoint(b,c),midpoint(c,a)
        faces.extend([(a,ab,ca),(b,bc,ab),(c,ca,bc),(ab,bc,ca)])
    return vertices, faces


_CROWN_VERTICES, _CROWN_FACES = _rounded_crown()


def _texture(color: tuple[int, int, int], seed: int) -> bytes:
    rng = random.Random(seed)
    pixels = []
    for _ in range(64 * 64):
        variation = rng.randrange(-12, 13)
        pixels.append(tuple(max(0, min(255, c + variation)) for c in color) + (255,))
    return encode_png_rgba(64, 64, pixels)


def light_scenery(
    scene: SceneSpec,
    points: list[Vec3],
    widths: tuple[float, ...],
    nearest: Callable[[float, float, float], tuple[float, float, int]],
    excluded_bounds: list[tuple[float, float, float, float]] | None = None,
) -> tuple[SceneSpec, dict[str, int]]:
    ground = next(m for m in scene.meshes if m.name == "3GRASS_terrain")
    bvh = BVHTree.FromPolygons(ground.positions, ground.faces, all_triangles=True)
    rng = random.Random(20261203)
    excluded_bounds = excluded_bounds or []
    batches: dict[str, tuple[list[Vec3], list[tuple[int, ...]]]] = {
        key: ([], []) for key in ("trees", "trunks", "bushes", "posts", "bands")
    }

    def sphere(kind: str, center: Vec3, scale: Vec3) -> None:
        vertices, faces = batches[kind]
        first = len(vertices)
        vertices.extend(tuple(center[j] + p[j] * scale[j] for j in range(3)) for p in _CROWN_VERTICES)
        faces.extend(tuple(first + i for i in face) for face in _CROWN_FACES)

    def cylinder(center: Vec3, radius: float, height: float) -> None:
        vertices, faces = batches["trunks"]
        first = len(vertices)
        for z in (0.0, height):
            vertices.extend((center[0] + radius * math.cos(i * math.tau / 6),
                             center[1] + radius * math.sin(i * math.tau / 6), center[2] + z) for i in range(6))
        for i in range(6):
            j = (i + 1) % 6
            faces.append((first + i, first + j, first + j + 6, first + i + 6))
        faces.append(tuple(first + i + 6 for i in range(6)))

    def box(kind: str, center: Vec3, size: Vec3) -> None:
        vertices, faces = batches[kind]
        first = len(vertices)
        vertices.extend((center[0] + x * size[0] / 2, center[1] + y * size[1] / 2,
                         center[2] + z * size[2] / 2) for x, y, z in
                        [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
                         (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)])
        faces.extend(tuple(first + i for i in face) for face in
                     [(0, 3, 2, 1), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)])

    counts = {"trees": 0, "bushes": 0, "guide_posts": 0}

    def surface(x: float, y: float) -> Vec3 | None:
        if any(a <= x <= c and b <= y <= d for a, b, c, d in excluded_bounds):
            return None
        hit, _, _, _ = bvh.ray_cast(Vector((x, y, 10000)), Vector((0, 0, -1)), 20000)
        return tuple(hit) if hit is not None else None

    # Crown proportions for the ten silhouettes used along the route.
    profiles = (
        (1.20, .95, .62), (1.05, 1.15, .55), (1.10, .95, .85),
        (.92, 1.06, 1.02), (1.05, .86, 1.15), (.84, .89, 1.28),
        (.76, .78, 1.48), (.66, .72, 1.64), (.92, 1.18, .83),
        (1.24, .81, .77),
    )
    for i in range(5, len(points) - 5, 8):
        a, b = points[i - 1], points[i + 1]
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy)
        nx, ny = -dy / length, dx / length
        for side in (-1, 1):
            if rng.random() < (0.78 if i > 2450 else 0.62):
                offset = side * rng.uniform(12, 65)
                x, y = points[i][0] + nx * offset, points[i][1] + ny * offset
                distance, _, index = nearest(x, y, 90)
                radius = rng.uniform(2.2, 3.8)
                base = surface(x, y)
                if base and distance > widths[index] / 2 + radius + 3:
                    height = rng.uniform(5, 8) if 850 < i < 1600 else rng.uniform(7, 13)
                    low_grove = 850 < i < 1600
                    px, py, pz = rng.choice(profiles[:3] if low_grove else profiles)
                    cylinder(base, radius * 0.075, height * 0.65)
                    for ox, oy, z, factor in [(0, 0, 0.72, 1), (0.5, 0.3, 0.67, 0.8), (-0.4, -0.3, 0.66, 0.75)]:
                        ox += rng.uniform(-.26,.26)
                        oy += rng.uniform(-.26,.26)
                        factor *= rng.uniform(.78,1.12)
                        sphere("trees", (x + ox * radius, y + oy * radius, base[2] + z * height),
                               (radius * factor * px, radius * factor * py, height * 0.30 * factor * pz))
                    counts["trees"] += 1
            offset = side * rng.uniform(5, 22)
            x, y = points[i][0] + nx * offset, points[i][1] + ny * offset
            distance, _, index = nearest(x, y, 40)
            base = surface(x, y)
            if base and distance > widths[index] / 2 + 1.8:
                radius = rng.uniform(0.5, 1.4)
                sphere("bushes", (x, y, base[2] + radius * 0.5), (radius, radius, radius * 0.8))
                counts["bushes"] += 1
            if i % 24 == 5:
                offset = side * (widths[i] / 2 + 1.0)
                x, y = points[i][0] + nx * offset, points[i][1] + ny * offset
                base = surface(x, y)
                if base:
                    box("posts", (x, y, base[2] + 0.45), (0.12, 0.12, 0.9))
                    box("bands", (x, y, base[2] + 0.65), (0.125, 0.125, 0.18))
                    counts["guide_posts"] += 1
    meshes = list(scene.meshes)
    material = {"trees": "mat_leaves", "trunks": "mat_bark", "bushes": "mat_leaves",
                "posts": "mat_post_white", "bands": "mat_post_black"}
    for name, (vertices, faces) in batches.items():
        if not faces:
            continue
        uvs = [tuple((vertices[i][0] / 4, vertices[i][2] / 4) for i in face) for face in faces]
        meshes.append(SpecMesh(f"SCENERY_{name}", material[name], vertices, faces, uvs))
    textures = dict(scene.textures)
    mappings = dict(scene.material_textures)
    for key, color, seed in [("leaves", (43, 82, 27), 10), ("bark", (80, 60, 39), 11),
                             ("post_white", (220, 218, 202), 12), ("post_black", (30, 30, 27), 13)]:
        textures[f"{key}.png"] = _texture(color, seed)
        mappings[f"mat_{key}"] = f"{key}.png"
    # Reuse the lightweight transparent foliage, with two intersecting cards per clump.
    from ..track.vine_texture import vine_texture

    vertices: list[Vec3] = []
    faces = []
    uvs = []
    for i in range(14, len(points)-10, 4):
        a,b = points[i-1],points[i+1]
        heading = math.atan2(b[1]-a[1],b[0]-a[0])
        for side in (-1,1):
            offset = side*(widths[i]/2+rng.uniform(1.05,3.8))
            x,y = points[i][0]-math.sin(heading)*offset,points[i][1]+math.cos(heading)*offset
            distance,_,j = nearest(x,y,15)
            base = surface(x,y)
            if base is None or distance < widths[j]/2+.95:
                continue
            h = rng.uniform(.25,.58)
            z = base[2]-.06
            angle = rng.uniform(0,math.tau)
            for rotation in (angle,angle+math.pi/2):
                dx,dy = math.cos(rotation)*h*.72, math.sin(rotation)*h*.72
                first = len(vertices)
                vertices.extend([(x-dx,y-dy,z),(x+dx,y+dy,z),(x+dx,y+dy,z+h),(x-dx,y-dy,z+h)])
                uv = ((.044,.29),(.203,.29),(.203,.98),(.044,.98))
                for corners in ((0,1,2,3),(3,2,1,0)):
                    faces.append(tuple(first+k for k in corners))
                    uvs.append(tuple(uv[k] for k in corners))
    if faces:
        meshes.append(SpecMesh("SCENERY_low_undergrowth","mat_vine", vertices,faces,uvs))
        textures.setdefault("vine.png", vine_texture())
        mappings.setdefault("mat_vine","vine.png")
    counts["undergrowth_clumps"] = len(faces)//4
    from ..track.tree_cutouts import tree_cutout

    tree_rng = random.Random(773)
    counts["billboard_trees"] = 0
    for species in range(3):
        vertices = []
        faces = []
        uvs = []
        for i in range(1220+species*13, len(points)-115, 36):
            if 1660 < i < 2450:
                continue
            a,b = points[i-1],points[i+1]
            heading = math.atan2(b[1]-a[1],b[0]-a[0])
            for side in (-1,1):
                offset = side*tree_rng.uniform(12,31)
                x = points[i][0]-math.sin(heading)*offset
                y = points[i][1]+math.cos(heading)*offset
                distance,_,j = nearest(x,y,55)
                base = surface(x,y)
                if base is None or distance < widths[j]/2+5.0:
                    continue
                height = tree_rng.uniform(5.3,9.5)
                z = base[2]-.16
                angle = tree_rng.uniform(0,math.tau)
                for rotation in (angle,angle+math.pi/2):
                    radius = height*(.31 if species==0 else .42)
                    dx,dy = math.cos(rotation)*radius,math.sin(rotation)*radius
                    first = len(vertices)
                    vertices.extend([(x-dx,y-dy,z),(x+dx,y+dy,z),(x+dx,y+dy,z+height),(x-dx,y-dy,z+height)])
                    uv = ((0,0),(1,0),(1,1),(0,1))
                    for corners in ((0,1,2,3),(3,2,1,0)):
                        faces.append(tuple(first+k for k in corners))
                        uvs.append(tuple(uv[k] for k in corners))
                counts["billboard_trees"] += 1
        if faces:
            tex,mat = f"tree_cutout_{species}.png",f"mat_tree_cutout_{species}"
            textures[tex] = tree_cutout(species)
            mappings[mat] = tex
            meshes.append(SpecMesh(f"SCENERY_billboard_trees_{species}",mat,vertices,faces,uvs))
    return SceneSpec(meshes, scene.helpers, textures, mappings), counts
