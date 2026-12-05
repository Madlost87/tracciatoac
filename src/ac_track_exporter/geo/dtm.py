"""Offline ESRI ASCII terrain grids, including seamless sampling across tiles.

Grid coordinates are always (easting, northing); rows in an ASCII file run
from north to south. A caller must explicitly supply the source projection.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path


class TerrainError(ValueError):
    """Invalid grid, missing coverage or NoData at a requested position."""


@dataclass(frozen=True)
class AsciiGrid:
    ncols: int
    nrows: int
    x_center: float
    y_center: float
    cellsize: float
    nodata: float
    values: tuple[tuple[float, ...], ...]

    @classmethod
    def load(cls, path: str | Path) -> AsciiGrid:
        with Path(path).open(encoding="utf-8-sig") as stream:
            header: dict[str, float] = {}
            for _ in range(6):
                parts = stream.readline().split()
                if len(parts) != 2:
                    raise TerrainError("ASCII grid needs six key/value header rows")
                try:
                    header[parts[0].lower()] = float(parts[1])
                except ValueError as exc:
                    raise TerrainError("invalid ASCII grid header value") from exc
            try:
                nc, nr = header["ncols"], header["nrows"]
                step = header["cellsize"]
                if not all(math.isfinite(v) for v in header.values()):
                    raise TerrainError("non-finite grid header")
                if nc != int(nc) or nr != int(nr) or nc < 2 or nr < 2 or step <= 0:
                    raise TerrainError("invalid grid dimensions or cell size")
                if nc * nr > 25_000_000:
                    raise TerrainError("grid exceeds 25 million cells; use smaller tiles")
                x = header["xllcenter"] if "xllcenter" in header else header["xllcorner"] + step / 2
                y = header["yllcenter"] if "yllcenter" in header else header["yllcorner"] + step / 2
                nd = header["nodata_value"]
                rows = tuple(tuple(float(v) for v in line.split()) for line in stream if line.strip())
            except (KeyError, ValueError, OverflowError) as exc:
                raise TerrainError(f"invalid ASCII grid: {exc}") from exc
        if len(rows) != int(nr) or any(len(row) != int(nc) for row in rows):
            raise TerrainError("grid data does not match header dimensions")
        if not all(math.isfinite(v) for row in rows for v in row):
            raise TerrainError("non-finite grid elevation")
        return cls(int(nc), int(nr), x, y, step, nd, rows)

    def value_at_center(self, x: float, y: float) -> float | None:
        col = round((x - self.x_center) / self.cellsize)
        row_south = round((y - self.y_center) / self.cellsize)
        if not 0 <= col < self.ncols or not 0 <= row_south < self.nrows:
            return None
        expected_x = self.x_center + col * self.cellsize
        expected_y = self.y_center + row_south * self.cellsize
        if abs(x - expected_x) > 1e-4 or abs(y - expected_y) > 1e-4:
            return None
        value = self.values[self.nrows - 1 - row_south][col]
        return None if value == self.nodata else value


class TerrainMosaic:
    def __init__(self, grids: list[AsciiGrid]) -> None:
        if not grids:
            raise TerrainError("no terrain grids supplied")
        self.grids = grids
        self.cellsize = grids[0].cellsize
        self.x0, self.y0 = grids[0].x_center, grids[0].y_center
        for grid in grids:
            if abs(grid.cellsize - self.cellsize) > 1e-8:
                raise TerrainError("terrain tiles have different cell sizes")
            for offset in ((grid.x_center - self.x0), (grid.y_center - self.y0)):
                q = offset / self.cellsize
                if abs(q - round(q)) > 1e-6:
                    raise TerrainError("terrain tiles do not share an aligned grid")

    def _value(self, x: float, y: float) -> float:
        for grid in self.grids:
            value = grid.value_at_center(x, y)
            if value is not None:
                return value
        raise TerrainError(f"NoData or missing terrain coverage at {x:.2f}, {y:.2f}")

    def sample(self, x: float, y: float) -> float:
        """Bilinear interpolation; never extrapolate or silently fill NoData."""
        if not math.isfinite(x) or not math.isfinite(y):
            raise TerrainError("non-finite sample coordinates")
        gx, gy = (x - self.x0) / self.cellsize, (y - self.y0) / self.cellsize
        ix, iy = math.floor(gx), math.floor(gy)
        tx, ty = gx - ix, gy - iy
        result = 0.0
        for dx, wx in ((0, 1 - tx), (1, tx)):
            for dy, wy in ((0, 1 - ty), (1, ty)):
                weight = wx * wy
                if weight > 1e-10:
                    result += weight * self._value(
                        self.x0 + (ix + dx) * self.cellsize,
                        self.y0 + (iy + dy) * self.cellsize,
                    )
        return result
