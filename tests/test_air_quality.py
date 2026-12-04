from osiris_analysis.air_quality.anomaly import HourlyPoint, daily_anomaly, hourly_anomaly, robust_z
from osiris_analysis.air_quality.status import (
    STATUS_NEGATIVE_VALID,
    STATUS_NO_NEARBY,
    STATUS_POSITIVE_WIND_UNKNOWN,
    STATUS_TIMESTAMP_UNCERTAIN,
    STATUS_UPWIND,
    event_status,
)
from osiris_analysis.air_quality.time import (
    eea_timezone_to_offset_hours,
    gios_archive_to_utc,
    warsaw_civil_to_utc,
)


def test_gios_summer_clock_is_cet_not_warsaw():
    source = "2024-05-12 15:00:00"
    assert gios_archive_to_utc(source) == "2024-05-12T14:00:00Z"
    assert warsaw_civil_to_utc(source) == "2024-05-12T13:00:00Z"
    assert gios_archive_to_utc("2024-01-12 15:00:00") == warsaw_civil_to_utc("2024-01-12 15:00:00")


def test_eea_timezone_uri():
    assert eea_timezone_to_offset_hours("http://dd.eionet.europa.eu/vocabulary/aq/timezone/UTC+01") == 1
    assert eea_timezone_to_offset_hours("http://dd.eionet.europa.eu/vocabulary/aq/timezone/UTC") == 0
    assert eea_timezone_to_offset_hours(None) is None


def test_robust_z_needs_variation_and_enough_controls():
    assert robust_z(10, [1, 1, 1, 1, 1]) is None
    assert robust_z(10, [1, 2, 3]) is None
    score = robust_z(10, [1, 2, 3, 4, 5])
    assert score is not None and score > 4


def test_hourly_candidate_needs_two_consecutive_hours():
    from datetime import datetime, timedelta

    start = datetime.fromisoformat("2024-05-12T01:00:00+00:00")
    points = []
    cursor = start - timedelta(days=14)
    while cursor < start:
        points.append(HourlyPoint(cursor.strftime("%Y-%m-%dT%H:%M:%SZ"), 10.0 + (cursor.day % 5)))
        cursor += timedelta(hours=1)
    start_utc = "2024-05-12T01:00:00Z"
    single = hourly_anomaly(
        points
        + [
            HourlyPoint("2024-05-12T01:00:00Z", 80.0),
            HourlyPoint("2024-05-12T02:00:00Z", 12.0),
        ],
        event_start_utc=start_utc,
    )
    assert single.candidate_z4 is False
    pair = hourly_anomaly(
        points
        + [
            HourlyPoint("2024-05-12T01:00:00Z", 80.0),
            HourlyPoint("2024-05-12T02:00:00Z", 80.0),
        ],
        event_start_utc=start_utc,
    )
    assert pair.candidate_z4 is True
    assert pair.max_run_hours_at_4 >= 2


def test_daily_series_is_not_an_hourly_candidate():
    points = [HourlyPoint(f"2024-05-{day:02d}T00:00:00Z", 15.0 + day) for day in range(1, 12)]
    points.append(HourlyPoint("2024-05-12T00:00:00Z", 200.0))
    result = daily_anomaly(points, event_date="2024-05-12")
    assert result.resolution == "daily"
    assert result.candidate_z4 is False
    assert result.event_robust_z is not None


def test_no_nearby_station_is_not_a_negative_observation():
    assert event_status(
        nearest_station_m=44_000,
        has_valid_series=False,
        candidate=False,
        wind=None,
        event_start_known=False,
    ) == STATUS_NO_NEARBY
    assert event_status(
        nearest_station_m=2_000,
        has_valid_series=True,
        candidate=False,
        wind=None,
        event_start_known=True,
    ) == STATUS_NEGATIVE_VALID
    assert event_status(
        nearest_station_m=2_000,
        has_valid_series=True,
        candidate=True,
        wind=None,
        event_start_known=True,
    ) == STATUS_POSITIVE_WIND_UNKNOWN
    assert event_status(
        nearest_station_m=2_000,
        has_valid_series=True,
        candidate=True,
        wind="upwind",
        event_start_known=True,
    ) == STATUS_UPWIND
    assert event_status(
        nearest_station_m=4_000,
        has_valid_series=True,
        candidate=False,
        wind=None,
        event_start_known=False,
    ) == STATUS_TIMESTAMP_UNCERTAIN
