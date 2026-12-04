"""Baseline z dni kontrolnych i próg kandydata anomalii powietrza.

Kandydat godzinowy: robust_z >= próg oraz co najmniej 2 kolejne godziny.
Dane dobowe nie spełniają warunku czasu trwania, nawet przy wysokim z.
"""

from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta

ROBUST_Z_SCALE = 0.6745
CANDIDATE_Z = 4.0
CANDIDATE_HOURS = 2
Z_THRESHOLDS = (3.0, 4.0, 5.0)


@dataclass(frozen=True)
class HourlyPoint:
    observed_at_utc: str
    value: float


@dataclass(frozen=True)
class AnomalyResult:
    resolution: str
    control_n: int
    event_robust_z: float | None
    max_robust_z_0_24h: float | None
    max_run_hours_at_4: int
    candidate_z3: bool
    candidate_z4: bool
    candidate_z5: bool
    max_0_3h: float | None
    max_0_6h: float | None
    max_0_12h: float | None
    max_0_24h: float | None
    hour_to_hour_change: float | None


def robust_z(value: float, baseline: list[float]) -> float | None:
    if len(baseline) < 5:
        return None
    center = _median(baseline)
    mad = _median([abs(item - center) for item in baseline])
    if mad == 0 or math.isnan(mad):
        return None
    return ROBUST_Z_SCALE * (value - center) / mad


def hourly_anomaly(
    points: list[HourlyPoint],
    *,
    event_start_utc: str | None,
    control_days: int = 14,
) -> AnomalyResult:
    ordered = sorted(points, key=lambda item: item.observed_at_utc)
    if event_start_utc is None:
        return _empty("hourly")
    start = _parse(event_start_utc)
    control_start = start - timedelta(days=control_days)
    by_hour: dict[int, list[float]] = defaultdict(list)
    for point in ordered:
        moment = _parse(point.observed_at_utc)
        if control_start <= moment < start:
            by_hour[moment.hour].append(point.value)
    scored: list[tuple[datetime, float, float | None]] = []
    for point in ordered:
        moment = _parse(point.observed_at_utc)
        z = robust_z(point.value, by_hour.get(moment.hour, []))
        scored.append((moment, point.value, z))
    event_z = _nearest_z(scored, start)
    window = [(moment, value, z) for moment, value, z in scored if start <= moment <= start + timedelta(hours=24)]
    return AnomalyResult(
        resolution="hourly",
        control_n=sum(len(items) for items in by_hour.values()),
        event_robust_z=event_z,
        max_robust_z_0_24h=_max_z(window),
        max_run_hours_at_4=_max_run(window, CANDIDATE_Z),
        candidate_z3=_candidate(window, 3.0),
        candidate_z4=_candidate(window, 4.0),
        candidate_z5=_candidate(window, 5.0),
        max_0_3h=_max_value(scored, start, 3),
        max_0_6h=_max_value(scored, start, 6),
        max_0_12h=_max_value(scored, start, 12),
        max_0_24h=_max_value(scored, start, 24),
        hour_to_hour_change=_step_change(scored, start),
    )


def daily_anomaly(
    points: list[HourlyPoint],
    *,
    event_date: str | None,
    control_days: int = 14,
) -> AnomalyResult:
    """Dobowy szereg. Kandydat godzinowy zostaje fałszywy: nie widać 2 godzin."""
    if event_date is None:
        return _empty("daily")
    event = datetime.fromisoformat(event_date + "T00:00:00+00:00")
    control = [
        point.value
        for point in points
        if event - timedelta(days=control_days) <= _parse(point.observed_at_utc) < event
    ]
    event_points = [point for point in points if point.observed_at_utc.startswith(event_date)]
    event_value = event_points[0].value if event_points else None
    z = robust_z(event_value, control) if event_value is not None else None
    return AnomalyResult(
        resolution="daily",
        control_n=len(control),
        event_robust_z=z,
        max_robust_z_0_24h=z,
        max_run_hours_at_4=0,
        candidate_z3=False,
        candidate_z4=False,
        candidate_z5=False,
        max_0_3h=None,
        max_0_6h=None,
        max_0_12h=None,
        max_0_24h=event_value,
        hour_to_hour_change=None,
    )


def _candidate(window: list[tuple[datetime, float, float | None]], threshold: float) -> bool:
    return _max_run(window, threshold) >= CANDIDATE_HOURS


def _max_run(window: list[tuple[datetime, float, float | None]], threshold: float) -> int:
    best = run = 0
    previous: datetime | None = None
    for moment, _value, z in window:
        if z is None or z < threshold or (previous and moment - previous != timedelta(hours=1)):
            run = 1 if z is not None and z >= threshold else 0
        else:
            run += 1
        best = max(best, run)
        previous = moment
    return best


def _max_z(window: list[tuple[datetime, float, float | None]]) -> float | None:
    values = [z for _moment, _value, z in window if z is not None]
    return max(values) if values else None


def _max_value(scored: list[tuple[datetime, float, float | None]], start: datetime, hours: int) -> float | None:
    values = [value for moment, value, _z in scored if start <= moment <= start + timedelta(hours=hours)]
    return max(values) if values else None


def _step_change(scored: list[tuple[datetime, float, float | None]], start: datetime) -> float | None:
    previous = [item for item in scored if item[0] <= start]
    if len(previous) < 2:
        return None
    return previous[-1][1] - previous[-2][1]


def _nearest_z(scored: list[tuple[datetime, float, float | None]], start: datetime) -> float | None:
    if not scored:
        return None
    moment, _value, z = min(scored, key=lambda item: abs(item[0] - start))
    if abs(moment - start) > timedelta(hours=1):
        return None
    return z


def _empty(resolution: str) -> AnomalyResult:
    return AnomalyResult(resolution, 0, None, None, 0, False, False, False, None, None, None, None, None)


def _median(values: list[float]) -> float:
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2


def _parse(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))
