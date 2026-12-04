import pytest

from osiris_analysis.matching.spatial import haversine_m, validate_wgs84_lat_lon


def test_epsg4326_lat_lon_order():
    lat, lon = validate_wgs84_lat_lon(52.3211, 21.0097)
    assert lat == 52.3211
    assert lon == 21.0097


def test_rejects_latitude_out_of_range():
    with pytest.raises(ValueError):
        validate_wgs84_lat_lon(95.0, 21.0)


def test_haversine_zero_distance():
    assert haversine_m(52.0, 21.0, 52.0, 21.0) == 0.0