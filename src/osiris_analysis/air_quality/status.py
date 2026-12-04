"""Status zdarzenia dla jakości powietrza. Jeden status główny."""

from __future__ import annotations

STATUS_POSITIVE_DOWNWIND = "positive_downwind"
STATUS_POSITIVE_WIND_UNKNOWN = "positive_wind_unknown"
STATUS_NEGATIVE_VALID = "negative_with_valid_station"
STATUS_UPWIND = "station_upwind"
STATUS_NO_NEARBY = "no_nearby_station"
STATUS_MISSING = "missing_measurements"
STATUS_UNAVAILABLE = "source_unavailable"
STATUS_TIMESTAMP_UNCERTAIN = "timestamp_uncertain"

NEARBY_M = 25_000


def event_status(
    *,
    nearest_station_m: float | None,
    has_valid_series: bool,
    candidate: bool,
    wind: str | None,
    event_start_known: bool,
    source_failed: bool = False,
) -> str:
    """wind: downwind, upwind albo None.

    Kandydat przy znanym wietrze od strony aktywa to positive_downwind.
    Kandydat bez wiatru to positive_wind_unknown.
    Kandydat pod wiatr zostaje station_upwind: pik nie jest przypisany do aktywa.
    Brak kandydata przy działającej stacji w 25 km to negative_with_valid_station,
    a nie no_nearby_station.
    """
    if source_failed and nearest_station_m is None:
        return STATUS_UNAVAILABLE
    if nearest_station_m is None or nearest_station_m > NEARBY_M:
        return STATUS_NO_NEARBY
    if not has_valid_series:
        return STATUS_MISSING
    if not event_start_known:
        return STATUS_TIMESTAMP_UNCERTAIN
    if candidate and wind == "downwind":
        return STATUS_POSITIVE_DOWNWIND
    if candidate and wind == "upwind":
        return STATUS_UPWIND
    if candidate:
        return STATUS_POSITIVE_WIND_UNKNOWN
    if wind == "upwind":
        return STATUS_UPWIND
    return STATUS_NEGATIVE_VALID
