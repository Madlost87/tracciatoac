"""Constrained triangulation joining terrain to the exact road-verge boundary."""

from __future__ import annotations

from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

from ..scenespec import SpecMesh


def stitch_ground(ground: SpecMesh, left_verge: SpecMesh, right_verge: SpecMesh) -> SpecMesh:
    """Cut a corridor from the terrain and reuse both outer verge edges.

    There is no lowered heightfield underneath the asphalt. Shared boundary
    constraints ensure a watertight join without skirts or floating ribbons.
    """
    positions = list(ground.positions)
    xy = [Vector((x, y)) for x, y, _ in positions]
    by_xy = {(x, y): i for i, (x, y, _) in enumerate(positions)}
    min_x, max_x = min(p[0] for p in positions), max(p[0] for p in positions)
    min_y, max_y = min(p[1] for p in positions), max(p[1] for p in positions)
    outer = [by_xy[x, y] for x, y in ((min_x, min_y), (max_x, min_y), (max_x, max_y), (min_x, max_y))]
    outer_left, inner_left = left_verge.positions[::2], left_verge.positions[1::2]
    inner_right, outer_right = right_verge.positions[::2], right_verge.positions[1::2]
    boundary = outer_left + list(reversed(outer_right))
    if outer_left[0] != outer_left[-1]:
        # Across each road end verge, asphalt and verge meet the terrain on three edges. The
        # terrain must split its closing edge at the same two points, or the joins are
        # T-junctions that flicker sky-coloured pixels.
        boundary = (outer_left + [inner_left[-1], inner_right[-1]] + list(reversed(outer_right))
                    + [inner_right[0], inner_left[0]])
    first = len(positions)
    positions.extend(boundary)
    xy.extend(Vector((x, y)) for x, y, _ in boundary)
    corridor = list(range(first, len(positions)))
    signed_area = sum(
        positions[a][0] * positions[b][1] - positions[b][0] * positions[a][1]
        for a, b in zip(corridor, corridor[1:] + corridor[:1], strict=True)
    )
    if signed_area < 0:
        corridor.reverse()
    verts, _, triangles, original_verts, _, original_faces = delaunay_2d_cdt(
        xy, [], [outer, corridor], 0, 0.0001, True,
    )
    final_positions = []
    for point, origins in zip(verts, original_verts, strict=True):
        if not origins:
            hits = []
            for a, b in zip(boundary, boundary[1:] + boundary[:1], strict=True):
                dx, dy = b[0] - a[0], b[1] - a[1]
                length_squared = dx * dx + dy * dy
                if length_squared == 0:
                    continue
                t = min(1.0, max(0.0, ((point[0] - a[0]) * dx + (point[1] - a[1]) * dy) / length_squared))
                distance_squared = (point[0] - a[0] - t * dx) ** 2 + (point[1] - a[1] - t * dy) ** 2
                if distance_squared < 1e-6:
                    hits.append(a[2] + t * (b[2] - a[2]))
            if not hits or max(hits) - min(hits) > 0.1:
                raise ValueError(f"intersecting verge constraints at {tuple(point)} with elevations {hits}")
            final_positions.append((float(point[0]), float(point[1]), sum(hits) / len(hits)))
            continue
        # A coincident grid vertex must use the exact boundary elevation.
        boundary_origins = [i for i in origins if i >= first]
        index = boundary_origins[0] if boundary_origins else origins[0]
        final_positions.append((float(point[0]), float(point[1]), positions[index][2]))
    faces = []
    uvs = []
    for triangle, origins in zip(triangles, original_faces, strict=True):
        if 1 in origins or 0 not in origins:
            continue
        a, b, c = triangle
        pa, pb, pc = [final_positions[i] for i in triangle]
        cross = (pb[0] - pa[0]) * (pc[1] - pa[1]) - (pb[1] - pa[1]) * (pc[0] - pa[0])
        ids = (a, b, c) if cross > 0 else (a, c, b)
        faces.append(ids)
        uvs.append(tuple((final_positions[i][0] / 16, final_positions[i][1] / 16) for i in ids))
    if not faces:
        raise ValueError("terrain triangulation produced no faces")
    return SpecMesh(ground.name, ground.material, final_positions, faces, uvs)
