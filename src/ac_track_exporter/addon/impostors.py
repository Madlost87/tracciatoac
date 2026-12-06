"""Vegetation impostors: CC0 Poly Haven plants baked to small PNGs (assets/vegetation/).

Every plant is two crossed vertical cards, both faces, with an alpha-tested material
(see scripts/bake_vegetation_impostors.py). A card is 8 triangles.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from pathlib import Path

import bpy
from mathutils import Vector

ASSETS = next((p / "assets" / "vegetation" for p in Path(__file__).resolve().parents
               if (p / "assets" / "vegetation").is_dir()), Path("assets/vegetation").resolve())

# UV rectangles (u0, v0, u1, v1); v0 is the ground line of the plant.
FULL = (0.0, 0.0, 1.0, 1.0)
BUSHES = [(0.0, 0.5, 0.5, 1.0), (0.5, 0.5, 1.0, 1.0), (0.0, 0.0, 0.5, 0.5), (0.5, 0.0, 1.0, 0.5)]
GRASS_STRIP = (0.0, 0.5, 1.0, 1.0)  # 2.5 m wide x 1.25 m tall at scale 1
WEEDS = [(k / 4, 0.0, (k + 1) / 4, 0.5) for k in range(4)]  # 1.2 m wide x 2.4 m tall cells


def available() -> bool:
    return all((ASSETS / f).is_file() for f in ("tree_broadleaf_0.png", "bushes_atlas.png", "verge_atlas.png"))


SURFACES = ASSETS.parent / "surfaces"  # large ground and road textures (scripts/prepare_surface_textures.py)


def load_image(file_name: str, folder: Path = ASSETS) -> bpy.types.Image:
    image = bpy.data.images.get(file_name)
    if image is None:
        image = bpy.data.images.load(str(folder / file_name))
        image.name = file_name
        image.pack()
    return image


def material(name: str, file_name: str, cutout: bool = True) -> bpy.types.Material:
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials["mat_leaves"].copy()
    mat.name = name
    node = next(n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE")
    node.image = load_image(file_name)
    node.interpolation = "Linear"
    if cutout:
        shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        mat.node_tree.links.new(node.outputs["Alpha"], shader.inputs["Alpha"])
    return mat


def swap_image(mat_name: str, file_name: str) -> bool:
    """Point an existing cutout material at an impostor image."""
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        return False
    node = next(n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE")
    node.image = load_image(file_name)
    node.interpolation = "Linear"
    return True


class Cards:
    """Batch of double-sided quads with explicit UVs, linked as one object."""

    def __init__(self) -> None:
        self.verts: list[tuple[float, float, float]] = []
        self.faces: list[tuple[int, int, int, int]] = []
        self.uvs: list[float] = []  # flat, one (u, v) per face corner in face order

    def quad(self, p: list[Vector], uv: tuple[float, float, float, float]) -> None:
        u0, v0, u1, v1 = uv
        corners = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
        first = len(self.verts)
        self.verts.extend((c.x, c.y, c.z) for c in p)
        self.faces.append((first, first + 1, first + 2, first + 3))
        for c in corners:
            self.uvs.extend(c)
        self.faces.append((first + 3, first + 2, first + 1, first))
        for c in corners[::-1]:
            self.uvs.extend(c)

    def xplant(self, x: float, y: float, z: float, height: float, width: float,
               uv: tuple[float, float, float, float], angle: float, sink: float = 0.15) -> None:
        for turn in (angle, angle + math.pi / 2):
            dx, dy = math.cos(turn) * width / 2, math.sin(turn) * width / 2
            self.quad([Vector((x - dx, y - dy, z - sink)), Vector((x + dx, y + dy, z - sink)),
                       Vector((x + dx, y + dy, z + height - sink)), Vector((x - dx, y - dy, z + height - sink))], uv)

    def ribbon(self, a: Vector, b: Vector, za: float, zb: float, height_a: float, height_b: float,
               uv: tuple[float, float, float, float]) -> None:
        self.quad([Vector((a.x, a.y, za)), Vector((b.x, b.y, zb)),
                   Vector((b.x, b.y, zb + height_b)), Vector((a.x, a.y, za + height_a))], uv)

    def triangles(self) -> int:
        return 2 * len(self.faces)

    def link(self, name: str, mat: bpy.types.Material) -> int:
        if not self.faces:
            return 0
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        layer = mesh.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", self.uvs)  # loops follow the face vertex order
        mesh.materials.append(mat)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return self.triangles()


# Cards whose foot must touch the ground: trees, olives, bushes, weeds (not fences or walls).
GROUNDED_MATERIALS = ("mat_cutout_tree", "mat_tree_cutout", "mat_cutout_bushes", "mat_cutout_verge")


def ground_card_feet(ground: Callable[[float, float], float | None], sink: float = 0.15,
                     prefixes: tuple[str, ...] = GROUNDED_MATERIALS) -> dict[str, float]:
    """Lower the two bottom corners of every vegetation card to ``sink`` m under the ground below them.

    A crossed card is planted flat at the height of its centre, so on a slope its downhill edge
    hangs in the air and shows the cut bottom of the picture (roots like cardboard). Only corners
    above ``ground - sink`` move, and only down: the top of the card stays where it was.
    """
    moved = cards = 0
    worst = 0.0
    for obj in bpy.data.objects:
        if obj.type != "MESH" or not obj.data.materials or obj.data.materials[0] is None:
            continue
        if not obj.data.materials[0].name.startswith(prefixes):
            continue
        world = obj.matrix_world
        inverse = world.inverted()
        done: set[int] = set()
        for poly in obj.data.polygons:
            if len(poly.vertices) != 4:
                continue
            key = min(poly.vertices)
            if key in done:  # the back face of a double-sided card shares its corners
                continue
            done.add(key)
            cards += 1
            corners = sorted(poly.vertices, key=lambda i: (world @ obj.data.vertices[i].co).z)[:2]
            for i in corners:
                v = obj.data.vertices[i]
                p = world @ v.co
                g = ground(p.x, p.y)
                if g is None or p.z <= g - sink:
                    continue
                worst = max(worst, p.z - g)
                v.co = inverse @ Vector((p.x, p.y, g - sink))
                moved += 1
        obj.data.update()
    return {"cards": cards, "corners_lowered": moved, "worst_gap_m": round(worst, 2)}
