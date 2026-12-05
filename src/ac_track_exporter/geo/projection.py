"""WGS84 <-> Transverse Mercator (Krueger series, 6th order; Karney 2011).

Used to turn OSM latitude/longitude into a LOCAL metric frame centred on the
route (docs/decisions/0012-local-projection.md):

* central meridian = route origin longitude, scale k0 = 1 (true distances
  along the meridian, scale error < 1e-6 within ~10 km);
* false northing chosen so that the origin maps to (0, 0);
* x = east, y = north, metres. Blender: X east, Y north, Z up.

Small coordinates matter: KN5 stores float32, which has ~0.5 m resolution at
UTM magnitudes (5 000 000 m) but sub-millimetre resolution within +-10 km.

The same functions with ``k0 = 0.9996`` and a zone meridian give standard UTM,
needed later to sample DTMs published in UTM/ETRS89 (ETRS89 and WGS84 differ by
< 1 m in Europe, negligible for this purpose; documented in docs/osm-import.md).

Accuracy target: < 1 mm forward/inverse round trip within 3 deg of the meridian.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

WGS84_A = 6378137.0
WGS84_F = 1.0 / 298.257223563

_N = WGS84_F / (2.0 - WGS84_F)
_E = math.sqrt(WGS84_F * (2.0 - WGS84_F))
_A_RECT = WGS84_A / (1.0 + _N) * (1.0 + _N**2 / 4.0 + _N**4 / 64.0 + _N**6 / 256.0)

_ALPHA = (
    _N / 2 - 2 * _N**2 / 3 + 5 * _N**3 / 16 + 41 * _N**4 / 180 - 127 * _N**5 / 288 + 7891 * _N**6 / 37800,
    13 * _N**2 / 48 - 3 * _N**3 / 5 + 557 * _N**4 / 1440 + 281 * _N**5 / 630 - 1983433 * _N**6 / 1935360,
    61 * _N**3 / 240 - 103 * _N**4 / 140 + 15061 * _N**5 / 26880 + 167603 * _N**6 / 181440,
    49561 * _N**4 / 161280 - 179 * _N**5 / 168 + 6601661 * _N**6 / 7257600,
    34729 * _N**5 / 80640 - 3418889 * _N**6 / 1995840,
    212378941 * _N**6 / 319334400,
)
_BETA = (
    _N / 2 - 2 * _N**2 / 3 + 37 * _N**3 / 96 - _N**4 / 360 - 81 * _N**5 / 512 + 96199 * _N**6 / 604800,
    _N**2 / 48 + _N**3 / 15 - 437 * _N**4 / 1440 + 46 * _N**5 / 105 - 1118711 * _N**6 / 3870720,
    17 * _N**3 / 480 - 37 * _N**4 / 840 - 209 * _N**5 / 4480 + 5569 * _N**6 / 90720,
    4397 * _N**4 / 161280 - 11 * _N**5 / 504 - 830251 * _N**6 / 7257600,
    4583 * _N**5 / 161280 - 108847 * _N**6 / 3991680,
    20648693 * _N**6 / 638668800,
)

#: Refuse points too far from the central meridian: the series degrades and a
#: track is never that wide. 3 degrees ~ 230 km at 45 N.
MAX_DELTA_LON_DEG = 3.0


def tm_forward(lat_deg: float, lon_deg: float, lon0_deg: float, k0: float = 1.0) -> tuple[float, float]:
    """(lat, lon) -> (easting, northing) without false easting/northing."""
    if not (-90.0 < lat_deg < 90.0) or not math.isfinite(lon_deg):
        raise ValueError(f"invalid latitude/longitude {lat_deg}, {lon_deg}")
    dlon = lon_deg - lon0_deg
    if abs(dlon) > MAX_DELTA_LON_DEG:
        raise ValueError(f"point is {dlon:.2f} deg from the central meridian (max {MAX_DELTA_LON_DEG})")
    phi = math.radians(lat_deg)
    lam = math.radians(dlon)
    sin_phi = math.sin(phi)
    t = math.sinh(math.atanh(sin_phi) - _E * math.atanh(_E * sin_phi))
    xi_p = math.atan2(t, math.cos(lam))
    eta_p = math.atanh(math.sin(lam) / math.sqrt(1.0 + t * t))
    xi, eta = xi_p, eta_p
    for j, a in enumerate(_ALPHA, start=1):
        xi += a * math.sin(2 * j * xi_p) * math.cosh(2 * j * eta_p)
        eta += a * math.cos(2 * j * xi_p) * math.sinh(2 * j * eta_p)
    return (k0 * _A_RECT * eta, k0 * _A_RECT * xi)


def tm_inverse(easting: float, northing: float, lon0_deg: float, k0: float = 1.0) -> tuple[float, float]:
    """(easting, northing) -> (lat, lon), inverse of :func:`tm_forward`."""
    xi = northing / (k0 * _A_RECT)
    eta = easting / (k0 * _A_RECT)
    xi_p, eta_p = xi, eta
    for j, b in enumerate(_BETA, start=1):
        xi_p -= b * math.sin(2 * j * xi) * math.cosh(2 * j * eta)
        eta_p -= b * math.cos(2 * j * xi) * math.sinh(2 * j * eta)
    tau_p = math.sin(xi_p) / math.sqrt(math.sinh(eta_p) ** 2 + math.cos(xi_p) ** 2)
    lam = math.atan2(math.sinh(eta_p), math.cos(xi_p))
    tau = tau_p
    for _ in range(20):  # Newton iteration (Karney 2011, eqs. 19-21)
        sigma = math.sinh(_E * math.atanh(_E * tau / math.sqrt(1.0 + tau * tau)))
        tau_i = tau * math.sqrt(1.0 + sigma * sigma) - sigma * math.sqrt(1.0 + tau * tau)
        dtau = (
            (tau_p - tau_i) / math.sqrt(1.0 + tau_i * tau_i)
            * (1.0 + (1.0 - _E * _E) * tau * tau)
            / ((1.0 - _E * _E) * math.sqrt(1.0 + tau * tau))
        )
        tau += dtau
        if abs(dtau) < 1e-14:
            break
    return (math.degrees(math.atan(tau)), lon0_deg + math.degrees(lam))


@dataclass(frozen=True)
class LocalFrame:
    """Local metric frame: TM with central meridian and origin at (lat0, lon0), k0 = 1."""

    lat0: float
    lon0: float

    def _origin_northing(self) -> float:
        return tm_forward(self.lat0, self.lon0, self.lon0)[1]

    def to_local(self, lat: float, lon: float) -> tuple[float, float]:
        e, n = tm_forward(lat, lon, self.lon0)
        return (e, n - self._origin_northing())

    def to_latlon(self, x: float, y: float) -> tuple[float, float]:
        return tm_inverse(x, y + self._origin_northing(), self.lon0)


def utm_zone(lon_deg: float) -> int:
    """Standard UTM zone number (no Norway/Svalbard exceptions)."""
    return int((lon_deg + 180.0) // 6.0) % 60 + 1


def utm_forward(lat_deg: float, lon_deg: float, zone: int | None = None) -> tuple[float, float, int]:
    """WGS84 -> UTM (northern hemisphere): (easting, northing, zone)."""
    z = zone if zone is not None else utm_zone(lon_deg)
    lon0 = -183.0 + 6.0 * z
    e, n = tm_forward(lat_deg, lon_deg, lon0, k0=0.9996)
    if lat_deg < 0:
        n += 10_000_000.0
    return (e + 500_000.0, n, z)
