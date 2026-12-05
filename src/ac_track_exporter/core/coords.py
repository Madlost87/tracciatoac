"""Blender -> Assetto Corsa coordinate conversion (pure Python).

Decision record: docs/decisions/0007-coordinate-conversion.md.
Full derivation: docs/coordinate-conversion.md.

Blender: right-handed, Z up, metres.
KN5/AC:  right-handed, Y up, metres (axes as measured by semiloker and
         matching moppius / KinG-InFeT exporters, see docs/source-research.md).

Basis change C (Blender -> AC), applied to points and directions::

    ac = (bx, bz, -by)

C is a proper rotation (-90 deg about X, det = +1), so triangle winding and
handedness are preserved and no index reordering is needed.

Matrices: Blender's ``Matrix`` is used with column vectors (translation in the
last column). We pass it in as 4 rows of 4 floats. The AC transform in the same
convention is ``A = C @ M @ C^-1``. KN5 stores the DirectX row-vector form,
i.e. ``A`` transposed, written row by row; translation ends up at indices
12, 13, 14 (confirmed by actools ``Mat4x4`` M41..M43 and moppius
``matrix[col][row]``).
"""

from __future__ import annotations

import math
from collections.abc import Sequence

from .model import Kn5Matrix, Vec2, Vec3

Matrix4Rows = Sequence[Sequence[float]]

# C as rows (column-vector convention).
_C = ((1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, -1.0, 0.0))
# C^-1 = C^T for a rotation.
_C_INV = ((1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 1.0, 0.0))


def blender_to_ac_vector(v: Sequence[float]) -> Vec3:
    """Convert a Blender point or direction to AC space."""
    return (float(v[0]), float(v[2]), -float(v[1]))


def blender_to_ac_uv(uv: Sequence[float]) -> Vec2:
    """Blender UV (origin bottom-left) -> DirectX UV (origin top-left).

    Uses ``v' = 1 - v``. moppius uses ``-v``; the two are identical under WRAP
    sampling. ``1 - v`` keeps [0,1] UVs in [0,1], which also works under CLAMP.
    Certainty: probable; visual in-game check pending (docs/testing-strategy.md).
    """
    return (float(uv[0]), 1.0 - float(uv[1]))


def _mat3_mul(a: Sequence[Sequence[float]], b: Sequence[Sequence[float]]) -> list[list[float]]:
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def blender_matrix_to_kn5(m: Matrix4Rows) -> Kn5Matrix:
    """Convert a Blender 4x4 (rows, column-vector convention) to KN5 bytes order.

    Raises ``ValueError`` if the matrix is not affine (last row != 0 0 0 1) or
    contains non-finite values: projective transforms have no KN5 meaning.
    """
    if len(m) != 4 or any(len(r) != 4 for r in m):
        raise ValueError("expected a 4x4 matrix")
    flat = [float(x) for r in m for x in r]
    if not all(math.isfinite(x) for x in flat):
        raise ValueError("matrix contains non-finite values")
    last = [float(x) for x in m[3]]
    if any(abs(a - b) > 1e-9 for a, b in zip(last, (0.0, 0.0, 0.0, 1.0), strict=True)):
        raise ValueError(f"matrix is not affine, last row = {last}")

    r = [[float(m[i][j]) for j in range(3)] for i in range(3)]
    t = (float(m[0][3]), float(m[1][3]), float(m[2][3]))
    ra = _mat3_mul(_mat3_mul(_C, r), _C_INV)
    ta = blender_to_ac_vector(t)
    # A (column-vector) = [[ra, ta], [0, 1]]; KN5 stores A^T row by row.
    out = (
        ra[0][0], ra[1][0], ra[2][0], 0.0,
        ra[0][1], ra[1][1], ra[2][1], 0.0,
        ra[0][2], ra[1][2], ra[2][2], 0.0,
        ta[0], ta[1], ta[2], 1.0,
    )
    return tuple(o + 0.0 for o in out)  # type: ignore[return-value]  # +0.0 normalises -0.0


def kn5_matrix_translation(m: Kn5Matrix) -> Vec3:
    return (m[12], m[13], m[14])


def transform_point(m: Matrix4Rows, p: Sequence[float]) -> Vec3:
    """Apply a Blender 4x4 (column-vector convention) to a point."""
    x, y, z = float(p[0]), float(p[1]), float(p[2])
    return (
        m[0][0] * x + m[0][1] * y + m[0][2] * z + m[0][3],
        m[1][0] * x + m[1][1] * y + m[1][2] * z + m[1][3],
        m[2][0] * x + m[2][1] * y + m[2][2] * z + m[2][3],
    )


def transform_direction(m: Matrix4Rows, d: Sequence[float]) -> Vec3:
    x, y, z = float(d[0]), float(d[1]), float(d[2])
    return (
        m[0][0] * x + m[0][1] * y + m[0][2] * z,
        m[1][0] * x + m[1][1] * y + m[1][2] * z,
        m[2][0] * x + m[2][1] * y + m[2][2] * z,
    )


def normal_matrix(m: Matrix4Rows) -> list[list[float]]:
    """Inverse-transpose of the upper 3x3, for transforming normals.

    Raises ``ValueError`` on a singular matrix (zero scale on an axis).
    """
    a = [[float(m[i][j]) for j in range(3)] for i in range(3)]
    det = (
        a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1])
        - a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0])
        + a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0])
    )
    if abs(det) < 1e-12:
        raise ValueError("singular transform (zero scale?)")
    # cofactor matrix / det == inverse-transpose
    cof = [
        [
            (a[(i + 1) % 3][(j + 1) % 3] * a[(i + 2) % 3][(j + 2) % 3])
            - (a[(i + 1) % 3][(j + 2) % 3] * a[(i + 2) % 3][(j + 1) % 3])
            for j in range(3)
        ]
        for i in range(3)
    ]
    return [[cof[i][j] / det for j in range(3)] for i in range(3)]


def normalize(v: Sequence[float], fallback: Vec3 = (0.0, 1.0, 0.0)) -> Vec3:
    length = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if length < 1e-12 or not math.isfinite(length):
        return fallback
    return (v[0] / length, v[1] / length, v[2] / length)


def determinant3(m: Matrix4Rows) -> float:
    a = m
    return float(
        a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1])
        - a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0])
        + a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0])
    )
