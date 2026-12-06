"""Build a local road project from ordered OSM coordinates and offline DTM tiles.

Run inside Blender with --python-exit-code 2. Source geodata and personal
paths belong in a *.local.json project, never in the shared repository.
Widths selected from regional classes remain estimates, not survey values.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bootstrap import bootstrap, script_args  # noqa: E402

bootstrap()

from ac_track_exporter.core.diagnostics import Report  # noqa: E402
from ac_track_exporter.geo.centerline import (  # noqa: E402
    centerline_from_route,
    continuous_grade,
    forced_grade,
    gaussian_smooth,
    repair_bumps,
)
from ac_track_exporter.geo.dtm import AsciiGrid, TerrainError, TerrainMosaic  # noqa: E402
from ac_track_exporter.geo.projection import LocalFrame, tm_forward  # noqa: E402
from ac_track_exporter.geo.road_builder import RoadOptions, road_metadata, road_scene  # noqa: E402
from ac_track_exporter.geo.route import Route  # noqa: E402
from ac_track_exporter.scenespec import SceneSpec, SpecHelper, SpecMesh, procedural_texture  # noqa: E402


def segment_projection(
    x: float, y: float, a: tuple[float, ...], b: tuple[float, ...]
) -> tuple[float, float]:
    dx, dy = b[0] - a[0], b[1] - a[1]
    denominator = dx * dx + dy * dy
    t = min(1.0, max(0.0, ((x - a[0]) * dx + (y - a[1]) * dy) / denominator)) if denominator else 0.0
    return math.hypot(x - a[0] - t * dx, y - a[1] - t * dy), t


class RoadIndex:
    """Spatial buckets for nearest-road distances and interpolated road levels."""

    def __init__(self, points: list[tuple[float, float, float]], cell: float = 25.0) -> None:
        self.points = points
        self.cell = cell
        self.buckets: dict[tuple[int, int], list[int]] = {}
        for i, p in enumerate(points[:-1]):
            key = math.floor(p[0] / cell), math.floor(p[1] / cell)
            self.buckets.setdefault(key, []).append(i)

    def nearest(self, x: float, y: float, radius: float) -> tuple[float, float, int]:
        kx, ky = math.floor(x / self.cell), math.floor(y / self.cell)
        cells = math.ceil(radius / self.cell) + 1
        best = math.inf, 0.0, 0
        for dx in range(-cells, cells + 1):
            for dy in range(-cells, cells + 1):
                for i in self.buckets.get((kx + dx, ky + dy), []):
                    a, b = self.points[i:i + 2]
                    distance, t = segment_projection(x, y, a, b)
                    if distance < best[0]:
                        best = distance, a[2] + t * (b[2] - a[2]), i
        return best


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", required=True)
    args = parser.parse_args(script_args())
    project_path = Path(args.project).resolve()
    cfg = json.loads(project_path.read_text(encoding="utf-8-sig"))
    base = project_path.parent
    source = (base / cfg["source_dir"]).resolve()
    output = (base / cfg["output_dir"]).resolve()
    output.mkdir(parents=True, exist_ok=True)
    route_data = json.loads((source / "route.json").read_text(encoding="utf-8"))
    route = Route(
        node_ids=route_data["node_ids"],
        latlon=[(p[1], p[0]) for p in route_data["coordinates"]],
        way_ids=route_data["way_ids"], closed=False,
        width_m=6.0, width_source="provisional regional width classes / fallback",
    )
    rep = Report()
    cl = centerline_from_route(route, spacing_m=2.0, smooth_sigma_m=4.0, report=rep)
    print(f"Centerline: {len(cl.points)} samples", flush=True)
    frame = LocalFrame(cl.origin_lat, cl.origin_lon)
    terrain = TerrainMosaic([AsciiGrid.load(p) for p in sorted((source / "dtm").glob("*.asc"))])
    background_path = source / "background-20m.asc"
    background = TerrainMosaic([AsciiGrid.load(background_path)]) if background_path.exists() else None

    def absolute_height(x: float, y: float, strict: bool = True) -> float:
        lat, lon = frame.to_latlon(x, y)
        east, north = tm_forward(lat, lon, 12.0)
        # Veneto Fuso 12: k=1, lon0=12, false easting=3,000,000 m.
        # WGS84/GRS80 differences are below the source raster's resolution.
        try:
            return terrain.sample(east + 3_000_000.0, north)
        except TerrainError:
            if strict or background is None:
                raise
            return background.sample(east + 3_000_000.0, north)

    raw = [absolute_height(x, y) for x, y, _ in cl.points]
    height_points, _ = gaussian_smooth(
        [(i * cl.spacing_m, z) for i, z in enumerate(raw)], False, cl.spacing_m, 5.0,
    )
    elevations = [p[1] for p in height_points]
    # Only the jolts: where the LiDAR caught a ditch or bank beside the asphalt (vertical
    # radius under bump_min_radius_m). Every other sample keeps its height and grade.
    bump_radius = float(cfg.get("bump_min_radius_m", 100.0))
    elevations, bump_stretches = repair_bumps(elevations, cl.spacing_m, bump_radius)
    print(f"Bumps repaired: {len(bump_stretches)} stretches, "
          f"{sum(b - a for a, b in bump_stretches):.0f} m", flush=True)
    # Stretches the driver flagged as "dunes" in game: one continuous climb/descent each.
    climbs = [(float(a), float(b)) for a, b in cfg.get("continuous_grade_m", [])]
    elevations = continuous_grade(elevations, cl.spacing_m, climbs)
    forced = [tuple(float(v) for v in item) for item in cfg.get("forced_grade_m", [])]
    elevations = forced_grade(elevations, cl.spacing_m, forced)
    print(f"Continuous-grade stretches: {climbs}", flush=True)
    print(f"Elevation: {elevations[0]:.1f} -> {elevations[-1]:.1f} m", flush=True)
    datum = raw[0]
    cl.points = [(x, y, z - datum) for (x, y, _), z in zip(cl.points, elevations, strict=True)]
    cl.source.update({
        "elevation_source": "Regione del Veneto · DTM LIDAR 5M · IODL 2.0",
        "elevation_origin_m": datum, "elevation_smoothing_sigma_m": 5.0,
        "bump_min_radius_m": bump_radius,
        "bumps_repaired_m": [[round(a, 1), round(b, 1)] for a, b in bump_stretches],
        "continuous_grade_m": [[a, b] for a, b in climbs],
        "forced_grade_m": [list(item) for item in forced],
        "attribution": (
            "© OpenStreetMap contributors (ODbL 1.0); "
            "Regione del Veneto – L.R. n. 28/76 – Formazione della Carta Tecnica Regionale (IODL 2.0)"
        ),
        "width_status": "ESTIMATED: regional classes and conservative fallback; not a measured road survey",
    })

    regional = json.loads((source / "regional-roads.geojson").read_text(encoding="utf-8"))
    regional_segments: list[tuple[tuple[float, float], tuple[float, float], int]] = []
    for f in regional["features"]:
        geometry = f["geometry"]
        lines = geometry["coordinates"] if geometry["type"] == "MultiLineString" else [geometry["coordinates"]]
        code = int(f["properties"].get("c_largh") or 0)
        for line in lines:
            local = [frame.to_local(p[1], p[0]) for p in line]
            regional_segments.extend((a, b, code) for a, b in zip(local, local[1:], strict=False))
    widths_raw: list[float] = []
    width_classes: list[int] = []
    horizontal_arc = 0.0
    for point_i, (x, y, _) in enumerate(cl.points):
        if point_i:
            horizontal_arc += math.dist(cl.points[point_i - 1][:2], (x, y))
        distance, code = min((segment_projection(x, y, a, b)[0], code) for a, b, code in regional_segments)
        code = code if distance <= 15.0 else 0
        width = {1: 3.2, 2: 4.5, 3: 6.5, 4: 8.5}.get(code, 4.5)
        if 3100 <= horizontal_arc <= 4890:
            width = 2.8  # visual estimate of the single-track Bisano section; not a measured width
        widths_raw.append(width)
        width_classes.append(code)
    width_points, _ = gaussian_smooth(
        [(i * cl.spacing_m, w) for i, w in enumerate(widths_raw)], False, cl.spacing_m, 8.0,
    )
    width_scale = 1.5
    widths = tuple(p[1] * width_scale for p in width_points)
    print(f"Estimated widths: {min(widths):.1f} -> {max(widths):.1f} m", flush=True)
    opt = RoadOptions(verge_width_m=0.6, verge_drop_m=0.05, walls=False, helper_height_m=0.4, widths_m=widths)
    spec = road_scene(cl, opt)
    # Reserve 100 m of the existing surveyed route for slowing after the finish.
    arc_total = sum(math.dist(a[:2],b[:2]) for a,b in zip(cl.points,cl.points[1:],strict=False))
    distance = 0.0
    finish_i = len(cl.points)-2
    for i,(a,b) in enumerate(zip(cl.points,cl.points[1:],strict=False)):
        distance += math.dist(a[:2],b[:2])
        if distance >= arc_total-100:
            finish_i = i+1
            break
    from ac_track_exporter.geo.road_builder import _frames

    tangent,normal = _frames(cl.points,False)[finish_i]
    helpers = []
    for h in spec.helpers:
        if h.name in ('AC_START_0','AC_PIT_0','AC_HOTLAP_START_0'):
            target_s = 31.0 if h.name == 'AC_PIT_0' else 34.0
            sample_s = 0.0
            spawn_i = 1
            for j,(a,b) in enumerate(zip(cl.points,cl.points[1:],strict=False)):
                sample_s += math.dist(a[:2],b[:2])
                if sample_s >= target_s:
                    spawn_i = j+1
                    break
            t,n = _frames(cl.points,False)[spawn_i]
            p = cl.points[spawn_i]
            lateral = -.5 if h.name == 'AC_PIT_0' else 0
            # KN5 vehicle helpers face local +Z, corresponding to Blender local -Y.
            h = SpecHelper(h.name,(p[0]+n[0]*lateral,p[1]+n[1]*lateral,p[2]+.4),
                           math.atan2(-t[0],t[1]) + math.pi)
        if h.name in ('AC_AB_START_L','AC_AB_START_R','AC_AB_FINISH_L','AC_AB_FINISH_R'):
            gate_i = finish_i
            if h.name.startswith('AC_AB_START'):
                gate_s = 0.0
                for j,(a,b) in enumerate(zip(cl.points,cl.points[1:],strict=False)):
                    gate_s += math.dist(a[:2],b[:2])
                    if gate_s >= 60:
                        gate_i = j+1
                        break
            tangent,normal = _frames(cl.points,False)[gate_i]
            side = 1 if h.name.endswith('_L') else -1
            p = cl.points[gate_i]
            lateral = side*(widths[gate_i]/2+1)
            h = SpecHelper(h.name,(p[0]+normal[0]*lateral,p[1]+normal[1]*lateral,p[2]+.4),
                           math.atan2(-tangent[0],tangent[1]))
        helpers.append(h)
    spec = SceneSpec(spec.meshes,helpers,spec.textures,spec.material_textures)
    index = RoadIndex(cl.points)

    # One shared heightfield avoids overlapping terrain ribbons at hairpins.
    step = 20.0 if background is not None else 10.0
    reach = 1000.0 if background is not None else 120.0
    low_x = math.floor((min(p[0] for p in cl.points) - reach) / step) * step
    low_y = math.floor((min(p[1] for p in cl.points) - reach) / step) * step
    high_x = max(p[0] for p in cl.points) + reach
    high_y = max(p[1] for p in cl.points) + reach
    nx, ny = math.ceil((high_x - low_x) / step), math.ceil((high_y - low_y) / step)
    pos: list[tuple[float, float, float]] = []
    lookup: dict[tuple[int, int], int] = {}
    clipped_terrain = 0
    min_clipped_road_distance = math.inf
    for iy in range(ny + 1):
        y = low_y + iy * step
        for ix in range(nx + 1):
            x = low_x + ix * step
            dist, road_z, road_i = index.nearest(x, y, 2 * step + 20 if background else reach + 20)
            if background is None and dist > reach:
                continue
            if dist < widths[road_i] / 2 + 2.6:
                continue  # the exact verge boundary replaces this part of the grid
            try:
                z = absolute_height(x, y, strict=False) - datum
            except TerrainError:
                if dist < widths[road_i] / 2 + 6:
                    raise
                # Trim the outer scenery to real coverage, never invent heights.
                clipped_terrain += 1
                min_clipped_road_distance = min(min_clipped_road_distance, dist)
                continue
            lookup[ix, iy] = len(pos)
            pos.append((x, y, z))
    faces: list[tuple[int, ...]] = []
    uvs: list[tuple[tuple[float, float], ...]] = []
    for ix, iy in lookup:
        keys = [(ix, iy), (ix + 1, iy), (ix + 1, iy + 1), (ix, iy + 1)]
        if all(key in lookup for key in keys):
            ids = tuple(lookup[key] for key in keys)
            faces.append(ids)
            uvs.append(tuple((pos[i][0] / 16, pos[i][1] / 16) for i in ids))
    ground = SpecMesh("3GRASS_terrain", "mat_grass", pos, faces, uvs)
    from ac_track_exporter.addon.terrain_adapter import stitch_ground

    ground = stitch_ground(ground, spec.meshes[1], spec.meshes[2])
    print(f"Terrain: {len(pos)} vertices, {len(faces)} quads, {clipped_terrain} outer samples clipped", flush=True)
    textures = dict(spec.textures)
    textures["road.png"] = procedural_texture("road", 512)
    textures["grass.png"] = procedural_texture("grass", 256)
    spec = SceneSpec(spec.meshes + [ground], spec.helpers, textures, spec.material_textures)
    from ac_track_exporter.addon.scenery_adapter import light_scenery

    excluded = []
    context_stats = {}
    context_path = source / "context-features.json"
    if context_path.exists():
        from ac_track_exporter.addon.context_adapter import open_context

        context_features = json.loads(context_path.read_text(encoding="utf-8"))
        spec, context_stats, excluded = open_context(spec, context_features, frame, index.nearest, widths)
    spec, scenery_stats = light_scenery(spec, cl.points, widths, index.nearest, excluded)
    # Road markings surveyed on Street View, 5 December 2026: centre line kind per stretch
    # (dashed, solid, double, none), edge lines, zebra crossings, slow-down bars.
    from ac_track_exporter.geo.road_builder import _frames
    from ac_track_exporter.track.road_markings import build_markings

    frames = _frames(cl.points, False)
    markings_spec = json.loads((Path(__file__).resolve().parents[1] / "assets/mizzole-markings-streetview.json")
                               .read_text(encoding="utf-8"))
    marker, markings_stats = build_markings(cl.points, widths, frames, markings_spec)
    print(f"Road markings: {markings_stats}, {len(marker.faces)} quads", flush=True)
    paint_path = Path(__file__).resolve().parents[1] / "assets/surfaces/road_paint.png"
    paint_material = "mat_post_white"
    textures_with_paint = dict(spec.textures)
    paint_mappings = dict(spec.material_textures)
    if paint_path.is_file():
        textures_with_paint["road_paint.png"] = paint_path.read_bytes()
        paint_mappings["mat_road_paint"] = "road_paint.png"
        paint_material = "mat_road_paint"
    lines_mesh = SpecMesh("SCENERY_road_markings", paint_material, marker.positions, marker.faces, marker.uvs)
    spec = SceneSpec(spec.meshes + [lines_mesh], spec.helpers, textures_with_paint, paint_mappings)
    from ac_track_exporter.track.surface_textures import surface_texture

    enhanced_textures = dict(spec.textures)
    for surface in ('road', 'grass', 'stone', 'roof', 'facade', 'bark', 'leaves'):
        enhanced_textures[f'{surface}.png'] = surface_texture(surface)
    natural_grass = Path(__file__).resolve().parents[1] / 'assets/surfaces/grass-natural-v1.png'
    if natural_grass.exists():
        enhanced_textures['grass.png'] = natural_grass.read_bytes()
    asphalt = source / "materials/asphalt_02_diff_1k.png"
    long_asphalt = Path(__file__).resolve().parents[1] / "assets/surfaces/road_provincial.png"
    meshes = spec.meshes
    # Station of every carriageway face (its v is arc / width_m), for the asphalt zones.
    road_mesh = next(m for m in meshes if m.name == "1ROAD_main")
    road_face_stations = [sum(v for _, v in face) / len(face) * cl.width_m for face in road_mesh.face_uvs]
    if long_asphalt.is_file():
        # Road-aligned UVs: u across the carriageway, one texture repeat every 16 m along it
        # (scripts/prepare_surface_textures.py), so no square tiles show on the asphalt.
        enhanced_textures["road.png"] = long_asphalt.read_bytes()
        along = cl.width_m / 16.0  # the strip's v is arc / width_m
        meshes = [
            SpecMesh(mesh.name, mesh.material, mesh.positions, mesh.faces,
                     [tuple((u, v * along) for u, v in face) for face in mesh.face_uvs])
            if mesh.name == "1ROAD_main" else mesh for mesh in meshes
        ]
    elif asphalt.is_file():
        enhanced_textures["road.png"] = asphalt.read_bytes()
        meshes = [
            SpecMesh(mesh.name, mesh.material, mesh.positions, mesh.faces,
                     [tuple((mesh.positions[i][0] / 3.0, mesh.positions[i][1] / 3.0)
                            for i in face) for face in mesh.faces])
            if mesh.name == "1ROAD_main" else mesh for mesh in meshes
        ]
    spec = SceneSpec(meshes, spec.helpers, enhanced_textures, spec.material_textures)
    from ac_track_exporter.addon.roadside_adapter import add_distant_props

    spec, distant_stats = add_distant_props(spec, cl.points, widths, index.nearest)
    print(f"Light scenery: {scenery_stats}", flush=True)

    import bpy
    from build_scene_blend import build_scene

    from ac_track_exporter.addon.blender_adapter import collect_document
    from ac_track_exporter.pipeline import export_package

    build_scene(spec)
    from ac_track_exporter.addon.event_adapter import build_event

    cutouts = {m.name for m in bpy.data.materials if m.name == "mat_vine" or m.name.startswith("mat_tree_cutout_")}
    for name in sorted(cutouts):
        vine_mat = bpy.data.materials[name]
        nodes = vine_mat.node_tree.nodes
        image_node = next(n for n in nodes if n.type == "TEX_IMAGE")
        shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
        vine_mat.node_tree.links.new(image_node.outputs["Alpha"], shader.inputs["Alpha"])
    from ac_track_exporter.addon.backdrop_adapter import green_backdrop
    from ac_track_exporter.addon.roadside_adapter import place_guardrails
    from ac_track_exporter.addon.surface_adapter import vary_surfaces

    surface_stats = vary_surfaces(road_face_stations)
    backdrop_stats = green_backdrop(cl.points, index.nearest)
    roadside_stats = place_guardrails(source, cl.points, widths)
    from ac_track_exporter.addon.roadside_adapter import drystone_walls

    roadside_stats["drystone"] = drystone_walls(cl.points, widths)
    event_stats = build_event(cl.points, widths)
    from ac_track_exporter.addon.sample_section import refine_sample_section

    # Street View-guided, lightweight finish of the first ~500 m (docs/references/).
    sample_stats = refine_sample_section(cl.points, widths, index.nearest)
    print(f"Sample section: {sample_stats}", flush=True)
    from ac_track_exporter.addon.fence_adapter import place_fences
    from ac_track_exporter.addon.furniture_adapter import place_furniture

    # Street View survey of 5 December 2026 (docs/references/street-view-full-route.md).
    roadside_stats["fences"] = place_fences(cl.points, widths, index.nearest)
    roadside_stats["furniture"] = place_furniture(cl.points, widths, index.nearest)
    print(f"Fences: {roadside_stats['fences']}", flush=True)
    night_sources = roadside_stats["furniture"].pop("night", []) if roadside_stats["furniture"] else []
    print(f"Furniture: {roadside_stats['furniture']}", flush=True)
    print(f"Night light sources: {len(night_sources)}", flush=True)
    from ac_track_exporter.addon.vegetation_adapter import impostor_vegetation

    vegetation_stats = impostor_vegetation(cl.points, widths, index.nearest)
    print(f"Vegetation: {vegetation_stats}", flush=True)
    from mathutils import Vector

    from ac_track_exporter.addon.fence_adapter import ground_bvh
    from ac_track_exporter.addon.impostors import ground_card_feet

    # Last vegetation step: no tree, olive or bush card hangs in the air on a slope.
    feet_bvh = ground_bvh()

    def ground_z(x: float, y: float) -> float | None:
        hit = feet_bvh.ray_cast(Vector((x, y, 10000)), Vector((0, 0, -1)), 20000)[0]
        return None if hit is None else float(hit.z)

    print(f"Card feet: {ground_card_feet(ground_z)}", flush=True)
    from ac_track_exporter.addon.horizon_adapter import horizon_skirt

    def background_height(x: float, y: float) -> float | None:
        try:
            return absolute_height(x, y, strict=False)
        except TerrainError:
            return None

    horizon_stats = horizon_skirt(datum, background_height)
    print(f"Horizon: {horizon_stats}", flush=True)
    from ac_track_exporter.addon.collision_adapter import collision_proxies, hide_proxies

    collision_stats = collision_proxies(cl.points, widths, index.nearest)
    print(f"Collisions: {collision_stats}", flush=True)
    cutouts |= {m.name for m in bpy.data.materials if m.name.startswith("mat_cutout_")}
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH":
            for polygon in obj.data.polygons:
                polygon.use_smooth = obj.name.startswith(('1ROAD_', '1GRASS_', '2GRASS_', '3GRASS_',
                                                          'SCENERY_horizon'))
    # Physical shoulder: the 0.6 m verge strips get their own, grippier surface.
    for old, new in (("1GRASS_verge_L", "1VERGE_L"), ("2GRASS_verge_R", "2VERGE_R")):
        if old in bpy.data.objects:
            bpy.data.objects[old].name = new
    meta = road_metadata(cl, cfg["slug"], cfg["name"], "ac_track_exporter")
    meta.country = 'Italy'
    meta.city = 'Mizzole - Castagne, Verona'
    meta.width = f'{min(widths):.1f}-{max(widths):.1f}'
    meta.description += (" Vegetation and asphalt textures from Poly Haven (CC0). Road widths estimated from"
                         " regional road classes, not measured; no AI line. Point-to-point, drive it in Practice.")
    collected = collect_document(bpy.context, meta)
    from dataclasses import replace

    from ac_track_exporter.core.model import BlendMode

    for idx, material in enumerate(collected.document.materials):
        if material.name in cutouts:
            collected.document.materials[idx] = replace(
                material, shader="ksPerPixelAT", alpha_tested=True, blend_mode=BlendMode.ALPHA_TO_COVERAGE,
                properties=tuple(replace(prop, value_a=.3 if material.name.startswith("mat_cutout_fence")
                                         else .45) if prop.name=="ksAlphaRef" else prop
                                 for prop in material.properties))
    collision_stats["hidden_proxy_nodes"] = hide_proxies(collected.document)
    from ac_track_exporter.track.surfaces import SurfaceDef

    # Grip, after the Kunos tracks installed locally (docs/decisions/0015): no drag on grass
    # (Kunos GRASS: 0.60/0, country-road "OFF" 0.70, "CUT" 0.80), a grippy shoulder.
    road_surfaces = {
        "GRASS": SurfaceDef("GRASS", friction=0.74, damping=0.0, wav="grass.wav", ff_effect="GRASS",
                            dirt_additive=0.4, is_valid_track=False, vibration_gain=0.25, vibration_length=0.5),
        "VERGE": SurfaceDef("VERGE", friction=0.88, damping=0.0, wav="grass.wav", ff_effect="GRASS",
                            dirt_additive=0.15, is_valid_track=True, vibration_gain=0.12, vibration_length=0.4),
    }
    print("Blender scene collected; writing package", flush=True)
    result = export_package(collected.document, meta, output, custom_surfaces=road_surfaces,
                            report=collected.report, replace=True)
    if cfg["slug"] == "actx_mizzole_castagne":
        import hashlib

        package = output / meta.slug
        relative = "extension/ext_config.ini"
        config_path = package / relative
        config_path.parent.mkdir(exist_ok=True)
        from ac_track_exporter.track.mizzole_lighting import night_config

        template = Path(__file__).resolve().parents[1] / "assets/mizzole-csp.ini"
        config_bytes = (template.read_text(encoding="ascii").rstrip() + "\n"
                        + night_config(cl.points, widths, night_sources)).encode("ascii")
        config_path.write_bytes(config_bytes)
        manifest_path = package / "ac_track_exporter.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["files"][relative] = hashlib.sha256(config_bytes).hexdigest()
        manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(result.report.format(), flush=True)
    # Store widths alongside the centerline; do not pretend schema 1 represents variable width.
    cl.save(output / "mizzole_castagne.centerline.json")
    (output / "width-profile.local.json").write_text(json.dumps({
        "widths_m": [round(w, 3) for w in widths], "regional_classes": width_classes,
        "status": "estimated, not measured", "fallback_m": 4.5,
    }), encoding="utf-8")
    if hasattr(bpy.context.scene, "ac_track"):
        settings = bpy.context.scene.ac_track
        settings.slug = meta.slug
        settings.track_name = meta.name
        settings.output_dir = str(output)
        settings.description = meta.description
        settings.author = meta.author
        settings.replace_output = True
        settings.tracks_dir = cfg.get("tracks_dir", "")
        settings.backup_dir = str(output / "backups")
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.region_3d.view_location = cl.points[0]
                area.spaces.active.region_3d.view_distance = 180.0
                area.spaces.active.show_region_ui = True
    blend_path = output / f"{cfg['slug']}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    arc = [0.0]
    for a, b in zip(cl.points, cl.points[1:], strict=False):
        arc.append(arc[-1] + math.dist(a[:2], b[:2]))
    grades = [(b[2] - a[2]) / math.dist(a[:2], b[:2]) for a, b in zip(cl.points, cl.points[1:], strict=False)]
    summary: dict[str, Any] = {
        "slug": cfg["slug"], "name": cfg["name"], "length_m": cl.length_m,
        "start_elevation_m": elevations[0], "finish_elevation_m": elevations[-1],
        "min_elevation_m": min(elevations), "max_elevation_m": max(elevations),
        "max_grade_percent": max(grades) * 100, "min_grade_percent": min(grades) * 100,
        "elevation_max_smoothing_change_m": max(abs(a - b) for a, b in zip(raw, elevations, strict=True)),
        "width_min_m": min(widths), "width_max_m": max(widths),
        "width_scale": width_scale, "width_estimated": True, "width_fallback_samples": width_classes.count(0),
        "centerline_samples": len(cl.points),
        "terrain_vertices": len(ground.positions), "terrain_faces": len(ground.faces),
        "scenery": scenery_stats,
        "context": context_stats,
        "event": event_stats,
        "roadside": roadside_stats,
        "surface_detail": surface_stats,
        "green_backdrop": backdrop_stats,
        "distant_props": distant_stats,
        "sample_section": sample_stats,
        "vegetation": vegetation_stats,
        "horizon": horizon_stats,
        "collisions": collision_stats,
        "surfaces": {k: {"friction": v.friction, "damping": v.damping} for k, v in road_surfaces.items()},
        "terrain_cell_m": step, "source_dtm_cell_m": terrain.cellsize,
        "background_source_cell_m": 25 if background is not None else None,
        "clipped_outer_terrain_samples": clipped_terrain,
        "nearest_clipped_terrain_to_road_m": min_clipped_road_distance if clipped_terrain else None,
        "terrain_join": "constrained triangulation sharing the exact outer verge edges",
        "vertices": sum(len(m.vertices) for m in collected.document.mesh_nodes()),
        "triangles": sum(m.triangle_count for m in collected.document.mesh_nodes()),
        "profile": [[round(s, 1), round(z, 2)] for s, z in zip(arc, elevations, strict=True)],
        "status": "prototype: not installed or verified in game",
    }
    (output / "build-summary.local.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8",
    )
    print(json.dumps({k: v for k, v in summary.items() if k != "profile"}, indent=2), flush=True)


if __name__ == "__main__":
    main()
