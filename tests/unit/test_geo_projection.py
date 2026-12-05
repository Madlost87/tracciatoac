import math

import pytest

from ac_track_exporter.geo.projection import LocalFrame, tm_forward, tm_inverse, utm_forward, utm_zone


def test_utm_reference_value_on_central_meridian():
    # Meridian arc to 45 N on WGS84 = 4 984 944.378 m; UTM scale 0.9996.
    e, n, zone = utm_forward(45.0, 9.0)
    assert zone == 32
    assert e == pytest.approx(500_000.0, abs=1e-6)
    assert n == pytest.approx(4_982_950.400, abs=0.001)


def test_meridian_arc_k1():
    assert tm_forward(45.0, 0.0, 0.0)[1] == pytest.approx(4_984_944.378, abs=0.001)


@pytest.mark.parametrize("lat,lon", [(36.6, 12.1), (45.3, 10.7), (47.1, 8.2), (40.0, 15.9)])
def test_round_trip_below_a_millimetre(lat, lon):
    lon0 = round(lon)
    e, n = tm_forward(lat, lon, lon0)
    la, lo = tm_inverse(e, n, lon0)
    # 1e-8 deg ~ 1 mm
    assert la == pytest.approx(lat, abs=1e-8) and lo == pytest.approx(lon, abs=1e-8)


def test_local_frame_origin_and_axes():
    f = LocalFrame(45.5, 9.2)
    assert f.to_local(45.5, 9.2) == pytest.approx((0.0, 0.0), abs=1e-6)
    x, y = f.to_local(45.5, 9.21)
    assert x > 0 and abs(y) < 1.0  # east is +x
    x, y = f.to_local(45.51, 9.2)
    assert y > 0 and abs(x) < 1e-6  # north is +y


def test_local_frame_distances_match_geodesic_scale():
    # 0.01 deg of latitude at 45.5 N is ~1111.5 m on WGS84 (meridian radius of curvature).
    f = LocalFrame(45.5, 9.2)
    x, y = f.to_local(45.51, 9.2)
    assert math.hypot(x, y) == pytest.approx(1111.5, rel=1e-3)


def test_far_from_meridian_refused():
    with pytest.raises(ValueError, match="central meridian"):
        tm_forward(45.0, 15.0, 9.0)


def test_utm_zone():
    assert utm_zone(9.0) == 32 and utm_zone(12.5) == 33 and utm_zone(-0.1) == 30
