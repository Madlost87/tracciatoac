import pytest

from ac_track_exporter.core.diagnostics import Report
from ac_track_exporter.core.geometry import Corner, MeshSource, bake_mesh, bounding_sphere

IDENT = ((1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))
UP = (0.0, 0.0, 1.0)


def quad_source(matrix=IDENT, slots=(0, 0), slot_materials=("a",)):
    pos = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)]
    uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
    corners = [Corner(i, UP, uvs[i], (1, 0, 0)) for i in (0, 1, 2, 0, 2, 3)]
    return MeshSource("1ROAD_q", matrix, pos, corners, [(0, 1, 2), (3, 4, 5)], list(slots), list(slot_materials))


def test_shared_vertices_deduplicated_and_converted():
    r = Report()
    nodes = bake_mesh(quad_source(), {"a": 0}, r)
    assert len(nodes) == 1
    n = nodes[0]
    assert n.name == "1ROAD_q"
    assert len(n.vertices) == 4 and n.indices == [0, 1, 2, 0, 2, 3]
    assert n.vertices[2].position == (1, 0, -1)  # Blender (1,1,0) -> AC (1,0,-1)
    assert n.vertices[0].normal == pytest.approx((0, 1, 0))
    assert n.vertices[0].uv == (0, 1)
    assert not r.issues


def test_world_matrix_applied():
    m = ((1, 0, 0, 5), (0, 1, 0, 0), (0, 0, 1, 2), (0, 0, 0, 1))
    n = bake_mesh(quad_source(m), {"a": 0}, Report())[0]
    assert n.vertices[0].position == (5, 2, 0)


def test_mirrored_transform_reverses_winding():
    m = ((-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))
    r = Report()
    n = bake_mesh(quad_source(m), {"a": 0}, r)[0]
    assert "GEO_MIRRORED" in r.codes()
    # normal is still up after inverse-transpose, triangle order is reversed
    assert n.vertices[0].normal == pytest.approx((0, 1, 0))
    p = [v.position for v in n.vertices]
    a, b, c = (p[i] for i in n.indices[:3])
    e1 = [b[k] - a[k] for k in range(3)]
    e2 = [c[k] - a[k] for k in range(3)]
    face_normal_y = e1[2] * e2[0] - e1[0] * e2[2]
    assert face_normal_y > 0  # geometric normal agrees with vertex normal (up)


def test_multi_material_split_into_sub_nodes():
    nodes = bake_mesh(quad_source(slots=(0, 1), slot_materials=("a", "b")), {"a": 0, "b": 1}, Report())
    assert [(n.name, n.material_index, n.triangle_count) for n in nodes] == [
        ("1ROAD_q_SUB0", 0, 1),
        ("1ROAD_q_SUB1", 1, 1),
    ]


def test_empty_slot_is_error():
    r = Report()
    assert bake_mesh(quad_source(slot_materials=(None,)), {"a": 0}, r) == []
    assert "MAT_EMPTY_SLOT" in r.codes()


def test_vertex_limit_split():
    r = Report()
    nodes = bake_mesh(quad_source(), {"a": 0}, r, max_vertices=3)
    assert len(nodes) == 2 and all(len(n.vertices) <= 3 for n in nodes)
    assert sum(n.triangle_count for n in nodes) == 2
    assert "GEO_SPLIT" in r.codes()


def test_singular_transform_is_error():
    r = Report()
    m = ((0, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))
    assert bake_mesh(quad_source(m), {"a": 0}, r) == []
    assert "GEO_SINGULAR_TRANSFORM" in r.codes()


def test_bounding_sphere_encloses_points():
    pts = [(0, 0, 0), (2, 0, 0), (0, 2, 0), (2, 2, 2)]
    c, r = bounding_sphere(pts)
    assert c == (1, 1, 1)
    assert all(sum((p[i] - c[i]) ** 2 for i in range(3)) ** 0.5 <= r + 1e-9 for p in pts)
