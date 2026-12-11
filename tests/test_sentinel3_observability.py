from datetime import datetime, timedelta, timezone

from osiris_analysis.sentinel3.status import (
    STATUS_NO_DETECTION,
    STATUS_NO_OVERPASS,
    STATUS_SOURCE_UNAVAILABLE,
    Overpass,
    ThermalSample,
    classic_lead_time_minutes,
    classify_observability,
    nearest_frp_distance_km,
)
from osiris_analysis.sentinel3.summary import build_matrix, load_clocks

UTC = timezone.utc
REPO = __import__("pathlib").Path(__file__).resolve().parents[1]


def _pass(start: datetime, status: str, *, valid: bool = False, footprint: bool = True, pixels: int = 0, asset: datetime | None = None) -> Overpass:
    return Overpass(
        sensing_start=start,
        sensing_end=start + timedelta(minutes=3),
        asset_time=asset if asset is not None else start,
        inside_footprint=footprint,
        status=status,
        valid=valid,
        frp_pixels=pixels,
    )


def test_late_extended_pass_does_not_replace_no_overpass():
    start = datetime(2024, 5, 12, 1, 30, tzinfo=UTC)
    late = _pass(start + timedelta(hours=7), "valid_observation_no_frp", valid=True)
    result = classify_observability(
        event_start=start,
        frp_product_available=True,
        overpasses=[late],
        thermal_samples=[],
        positive_frp_observations=0,
        frp_distances_km=[0.0],
    )
    assert result.primary_status == STATUS_NO_OVERPASS
    assert result.observable_during_fire == "false"
    assert result.detected_during_fire == "not_evaluable"
    assert result.post_fire_observation is True
    assert result.nearest_frp_distance_km is None


def test_missing_valid_observation_is_not_evaluable():
    start = datetime(2026, 2, 27, 17, 20, tzinfo=UTC)
    cloudy = _pass(start + timedelta(hours=1), "cloud_obscured")
    result = classify_observability(
        event_start=start,
        frp_product_available=True,
        overpasses=[cloudy],
        thermal_samples=[],
        positive_frp_observations=0,
        frp_distances_km=[],
    )
    assert result.detected_during_fire == "not_evaluable"
    assert result.observable_during_fire == "false"
    assert result.primary_status != STATUS_NO_DETECTION


def test_missing_product_is_not_a_false_negative():
    start = datetime(2019, 1, 4, 22, 38, tzinfo=UTC)
    result = classify_observability(
        event_start=start,
        frp_product_available=False,
        overpasses=[_pass(start + timedelta(hours=1), "valid_observation_no_frp", valid=True)],
        thermal_samples=[],
        positive_frp_observations=0,
        frp_distances_km=[],
    )
    assert result.primary_status == STATUS_SOURCE_UNAVAILABLE
    assert result.detected_during_fire == "not_evaluable"
    assert result.detected_during_fire != "false"


def test_unknown_start_has_no_classic_lead_time():
    detected_at = datetime(2025, 6, 29, 8, 23, tzinfo=UTC)
    assert classic_lead_time_minutes(None, detected_at, True) is None
    result = classify_observability(
        event_start=None,
        frp_product_available=True,
        overpasses=[_pass(detected_at, "positive_frp", pixels=1)],
        thermal_samples=[],
        positive_frp_observations=1,
        frp_distances_km=[1.2],
    )
    assert result.primary_status == "event_time_uncertain"
    assert result.lead_time_minutes is None


def test_nearest_distance_is_null_when_no_frp_pixels():
    assert nearest_frp_distance_km(0, [0.0, 4.2]) is None
    assert nearest_frp_distance_km(2, [0.0, 4.2]) == 0.0


def test_marywilska_matches_the_fire_window_rules():
    clocks = load_clocks(REPO / "config" / "historical_events.yaml")
    rows, _timeline = build_matrix(REPO / "data" / "sentinel3", clocks)
    marywilska = next(row for row in rows if row["event_id"] == "2024-05-12-mirbud-marywilska44")
    assert marywilska["observable_during_fire"] == "false"
    assert marywilska["detected_during_fire"] == "not_evaluable"
    assert marywilska["primary_status"] == "no_overpass_during_fire"
    assert marywilska["post_fire_observation"] == "true"
    assert marywilska["official_frp_detection"] == "false"
    assert marywilska["post_fire_thermal_candidate"] == "false"
    assert marywilska["nearest_frp_distance_km"] == ""
    assert marywilska["window_basis"] == "assumed"
    assert marywilska["lead_time_minutes"] == ""
