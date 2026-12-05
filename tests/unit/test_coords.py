import math

import pytest

from ac_track_exporter.core import coords

IDENT = ((1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))


def test_vector_basis_change():
    # Blender up (+Z) -> AC up (+Y); Blender +Y -> AC -Z; X unchanged.
    assert coords.blender_to_ac_vector((0, 0, 1)) == (0, 1, -0.0)
    assert coords.blender_to_ac_vector((0, 1, 0)) == (0, 0, -1)
    assert coords.blender_to_ac_vector((1, 0, 0)) == (1, 0, -0.0)


def test_basis_change_preserves_handedness():
    # cross(X, Y) == Z must hold after conversion (proper rotation, det +1)
    x = coords.blender_to_ac_vector((1, 0, 0))
    y = coords.blender_to_ac_vector((0, 1, 0))
    z = coords.blender_to_ac_vector((0, 0, 1))
    cross = (x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0])
    assert cross == pytest.approx(z)


def test_uv_flip():
    assert coords.blender_to_ac_uv((0.25, 0.0)) == (0.25, 1.0)
    assert coords.blender_to_ac_uv((0.25, 1.0)) == (0.25, 0.0)


def test_identity_matrix():
    assert coords.blender_matrix_to_kn5(IDENT) == (1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1)


def test_translation_lands_at_12_13_14():
    m = ((1, 0, 0, 10), (0, 1, 0, 20), (0, 0, 1, 30), (0, 0, 0, 1))
    k = coords.blender_matrix_to_kn5(m)
    assert coords.kn5_matrix_translation(k) == (10, 30, -20)
    assert k[3] == k[7] == k[11] == 0 and k[15] == 1


def test_rotation_about_blender_z_is_rotation_about_ac_y():
    a = math.radians(90)
    m = ((math.cos(a), -math.sin(a), 0, 0), (math.sin(a), math.cos(a), 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))
    k = coords.blender_matrix_to_kn5(m)
    # Row-vector convention: point p (AC) maps to p @ R. Blender +Y local axis
    # rotated 90deg about Z points to Blender -X -> AC -X.
    local_fwd_ac = coords.blender_to_ac_vector((0, 1, 0))  # (0,0,-1)
    out = tuple(sum(local_fwd_ac[i] * k[i * 4 + j] for i in range(3)) for j in range(3))
    assert out == pytest.approx(coords.blender_to_ac_vector((-1, 0, 0)))


def test_matrix_consistent_with_vector_conversion():
    m = ((0.5, -1.2, 0.3, 4), (0.7, 0.1, -0.9, -2), (0.2, 0.4, 1.1, 7), (0, 0, 0, 1))
    p = (1.5, -2.0, 0.25)
    expected = coords.blender_to_ac_vector(coords.transform_point(m, p))
    k = coords.blender_matrix_to_kn5(m)
    q = coords.blender_to_ac_vector(p)
    got = tuple(sum(q[i] * k[i * 4 + j] for i in range(3)) + k[12 + j] for j in range(3))
    assert got == pytest.approx(expected)


def test_non_affine_matrix_rejected():
    with pytest.raises(ValueError, match="affine"):
        coords.blender_matrix_to_kn5(((1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 1, 1)))


def test_nan_matrix_rejected():
    with pytest.raises(ValueError, match="non-finite"):
        coords.blender_matrix_to_kn5(((math.nan, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))


def test_normal_matrix_non_uniform_scale():
    m = ((2, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))
    n = coords.normal_matrix(m)
    assert n[0][0] == pytest.approx(0.5) and n[1][1] == pytest.approx(1.0)


def test_normal_matrix_singular():
    with pytest.raises(ValueError, match="singular"):
        coords.normal_matrix(((0, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
