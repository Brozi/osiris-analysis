"""Status obserwowalności SLSTR.

Okno główne pożaru to rzeczywisty koniec ognia, a gdy go nie ma — start + 4 h.
Okno rozszerzone sięga start + 12 h i nie zmienia statusu z okna głównego.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

ASSUMED_FIRE_HOURS = 4
EXTENDED_HOURS = 12
THERMAL_CANDIDATE_Z = 4.0
FIRE_THERMAL_QUANTITIES = frozenset({"S7_BT_3.74um", "S7_minus_S8_BT"})

STATUS_SOURCE_UNAVAILABLE = "source_not_available_for_event_date"
STATUS_TIME_UNCERTAIN = "event_time_uncertain"
STATUS_NO_OVERPASS = "no_overpass_during_fire"
STATUS_OUTSIDE_SWATH = "overpass_outside_measured_swath"
STATUS_CLOUD = "cloud_or_quality_obscured"
STATUS_NO_DETECTION = "observable_no_detection"
STATUS_DETECTED = "detected"

_CLOUD_OR_QUALITY = frozenset(
    {
        "cloud_obscured",
        "cloud_or_quality_uncertain",
        "invalid_or_low_quality_observation",
    }
)
_EVIDENCE_RANK = {
    STATUS_NO_OVERPASS: 0,
    STATUS_OUTSIDE_SWATH: 1,
    STATUS_CLOUD: 2,
    STATUS_NO_DETECTION: 3,
    STATUS_DETECTED: 4,
}


@dataclass(frozen=True)
class FireWindow:
    basis: str
    start: datetime | None
    fire_end: datetime | None
    extended_end: datetime | None


@dataclass(frozen=True)
class Overpass:
    sensing_start: datetime
    sensing_end: datetime
    asset_time: datetime | None
    inside_footprint: bool
    status: str
    valid: bool
    frp_pixels: int


@dataclass(frozen=True)
class ThermalSample:
    observed_at: datetime | None
    robust_z: float | None
    quantity: str
    cloud: str
    on_grid: bool


@dataclass(frozen=True)
class Observability:
    primary_status: str
    observable_during_fire: str
    detected_during_fire: str
    post_fire_observation: bool
    post_fire_thermal_candidate: str
    official_frp_detection: bool
    nearest_frp_distance_km: float | None
    lead_time_minutes: int | None
    window: FireWindow


def parse_utc(value: str | None) -> datetime | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text or text.lower() in {"null", "none"}:
        return None
    return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(timezone.utc)


def fire_window(
    event_start: datetime | None,
    event_end: datetime | None = None,
    active_flame_end: datetime | None = None,
) -> FireWindow:
    if event_start is None:
        return FireWindow("unknown", None, None, None)
    real_end = active_flame_end or event_end
    extended_end = event_start + timedelta(hours=EXTENDED_HOURS)
    if real_end is not None:
        return FireWindow("real", event_start, real_end, max(real_end, extended_end))
    return FireWindow(
        "assumed",
        event_start,
        event_start + timedelta(hours=ASSUMED_FIRE_HOURS),
        extended_end,
    )


def nearest_frp_distance_km(positive_frp_observations: int, distances: list[float | None]) -> float | None:
    """Brak pikseli FRP zostawia odległość pustą, także gdy w danych stoi 0."""
    if positive_frp_observations <= 0:
        return None
    usable = [distance for distance in distances if distance is not None]
    if not usable:
        return None
    return min(usable)


def classic_lead_time_minutes(
    event_start: datetime | None,
    detection_time: datetime | None,
    detected: bool,
) -> int | None:
    if event_start is None or detection_time is None or not detected:
        return None
    return int((detection_time - event_start).total_seconds() // 60)


def _overlaps(start: datetime, end: datetime, window_start: datetime, window_end: datetime) -> bool:
    return start < window_end and end > window_start


def _during(overpass: Overpass, window: FireWindow) -> bool:
    if window.start is None or window.fire_end is None:
        return False
    return _overlaps(overpass.sensing_start, overpass.sensing_end, window.start, window.fire_end)


def _after_fire(moment: datetime | None, window: FireWindow) -> bool:
    if moment is None or window.fire_end is None or window.extended_end is None:
        return False
    return window.fire_end < moment <= window.extended_end


def _evidence(overpass: Overpass) -> str | None:
    if overpass.frp_pixels > 0 or overpass.status in {"positive_frp", "detected"}:
        return STATUS_DETECTED
    if overpass.valid or overpass.status == "valid_observation_no_frp":
        return STATUS_NO_DETECTION
    if overpass.status in _CLOUD_OR_QUALITY:
        return STATUS_CLOUD
    if overpass.status == "overpass_outside_granule" and overpass.inside_footprint:
        return STATUS_OUTSIDE_SWATH
    return None


def _thermal_candidate(samples: list[ThermalSample], window: FireWindow) -> str:
    if window.basis == "unknown":
        return "not_evaluable"
    post = [sample for sample in samples if sample.on_grid and _after_fire(sample.observed_at, window)]
    if not post:
        return "not_evaluable"
    for sample in post:
        if sample.quantity not in FIRE_THERMAL_QUANTITIES:
            continue
        if sample.cloud != "clear" or sample.robust_z is None:
            continue
        if sample.robust_z >= THERMAL_CANDIDATE_Z:
            return "true"
    return "false"


def classify_observability(
    *,
    event_start: datetime | None,
    event_end: datetime | None = None,
    active_flame_end: datetime | None = None,
    frp_product_available: bool,
    overpasses: list[Overpass],
    thermal_samples: list[ThermalSample],
    positive_frp_observations: int,
    frp_distances_km: list[float | None],
) -> Observability:
    window = fire_window(event_start, event_end, active_flame_end)
    official = positive_frp_observations > 0
    distance = nearest_frp_distance_km(positive_frp_observations, frp_distances_km)
    post_fire = any(_after_fire(item.asset_time, window) for item in overpasses) or any(
        sample.on_grid and _after_fire(sample.observed_at, window) for sample in thermal_samples
    )
    thermal = _thermal_candidate(thermal_samples, window)

    if not frp_product_available:
        return Observability(
            STATUS_SOURCE_UNAVAILABLE,
            "unknown",
            "not_evaluable",
            post_fire,
            thermal,
            official,
            distance,
            None,
            window,
        )
    if window.basis == "unknown":
        return Observability(
            STATUS_TIME_UNCERTAIN,
            "unknown",
            "not_evaluable",
            False,
            "not_evaluable",
            official,
            distance,
            None,
            window,
        )

    best = STATUS_NO_OVERPASS
    detection_time: datetime | None = None
    for overpass in overpasses:
        if not _during(overpass, window):
            continue
        evidence = _evidence(overpass)
        if evidence is None:
            continue
        if _EVIDENCE_RANK[evidence] > _EVIDENCE_RANK[best]:
            best = evidence
        if evidence == STATUS_DETECTED:
            moment = overpass.asset_time or overpass.sensing_start
            if detection_time is None or moment < detection_time:
                detection_time = moment

    detected_flag = "true" if best == STATUS_DETECTED else "false" if best == STATUS_NO_DETECTION else "not_evaluable"
    observable = "true" if best in {STATUS_DETECTED, STATUS_NO_DETECTION} else "false"
    return Observability(
        best,
        observable,
        detected_flag,
        post_fire,
        thermal,
        official,
        distance,
        classic_lead_time_minutes(event_start, detection_time, best == STATUS_DETECTED),
        window,
    )
