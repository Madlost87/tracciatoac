"""Real-world road import: OpenStreetMap -> local metric centerline -> road scene.

Pure Python, no network except :func:`osm.fetch_overpass` (explicit CLI command).
Workflow and licensing: docs/osm-import.md.
"""
