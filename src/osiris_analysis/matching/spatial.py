from __future__ import annotations

import math

EARTH_RADIUS_M = 6_371_000.0


def validate_wgs84_lat_lon(latitude: float, longitude: float) -> tuple[float, float]:
    """
    Ensure EPSG:4326 order: latitude first, then longitude.

    Returns (latitude, longitude) unchanged if valid.
    """
    if not -90.0 <= latitude <= 90.0:
        raise ValueError(f"latitude out of range: {latitude}")
    if not -180.0 <= longitude <= 180.0:
        raise ValueError(f"longitude out of range: {longitude}")
    return latitude, longitude


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in metres (WGS84 lat/lon in degrees)."""
    lat1, lon1 = validate_wgs84_lat_lon(lat1, lon1)
    lat2, lon2 = validate_wgs84_lat_lon(lat2, lon2)
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))