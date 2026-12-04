"""Podsumowanie serii GIOŚ: status zdarzenia, CSV i wykresy."""

from __future__ import annotations

import csv
import json
from datetime import datetime, timedelta
from pathlib import Path

from osiris_analysis.air_quality.anomaly import HourlyPoint, daily_anomaly, hourly_anomaly
from osiris_analysis.air_quality.status import event_status
from osiris_analysis.air_quality.time import gios_archive_to_utc
from osiris_analysis.config_loader import load_historical_events

POLLUTANT_ORDER = ("PM10", "PM2.5", "CO", "NO2", "SO2")


def series_points(rows: list[dict]) -> tuple[str, list[HourlyPoint]]:
    points: list[HourlyPoint] = []
    codes: list[str] = []
    for row in rows:
        value = row.get("Wartość")
        if value is None or row.get("Data") is None:
            continue
        codes.append(str(row.get("Kod stanowiska") or ""))
        points.append(HourlyPoint(gios_archive_to_utc(str(row["Data"])), float(value)))
    resolution = "daily" if any(code.endswith("24g") for code in codes) else _resolution(points)
    return resolution, points


def _resolution(points: list[HourlyPoint]) -> str:
    if len(points) < 3:
        return "unknown"
    moments = sorted(datetime.fromisoformat(point.observed_at_utc.replace("Z", "+00:00")) for point in points)
    gaps = [(b - a).total_seconds() / 3600 for a, b in zip(moments, moments[1:])]
    gaps.sort()
    median = gaps[len(gaps) // 2]
    if median >= 18:
        return "daily"
    if median <= 1.5:
        return "hourly"
    return "other"


def analyze_manifest(cache: Path, events_path: Path) -> list[dict[str, str]]:
    manifest = json.loads((cache / "manifest.json").read_text(encoding="utf-8"))
    events = {event.event_id: event for event in load_historical_events(events_path)}
    by_event: dict[str, list[dict]] = {event_id: [] for event_id in events}
    for item in manifest:
        resolution, points = series_points(json.loads((cache / "series" / f"{item['sensor_id']}.json").read_text()))
        for event_id, distance in item["distance_m"].items():
            event = events[event_id]
            if resolution == "hourly" and event.event_start_utc:
                stats = hourly_anomaly(points, event_start_utc=event.event_start_utc)
            elif resolution == "daily":
                day = _civil_date(event)
                stats = daily_anomaly(points, event_date=day)
            else:
                stats = hourly_anomaly(points, event_start_utc=event.event_start_utc)
            by_event[event_id].append(
                {
                    "station_id": item["station_id"],
                    "station_name": item["station_name"],
                    "sensor_id": item["sensor_id"],
                    "pollutant": item["pollutant"],
                    "distance_m": distance,
                    "n": len(points),
                    "resolution": stats.resolution,
                    "candidate_z4": stats.candidate_z4,
                    "candidate_z3": stats.candidate_z3,
                    "candidate_z5": stats.candidate_z5,
                    "max_run": stats.max_run_hours_at_4,
                    "event_z": stats.event_robust_z,
                    "max_z": stats.max_robust_z_0_24h,
                    "points": points,
                }
            )
    rows = []
    for event_id, event in events.items():
        if event_id in {"2019-01-04-pfleiderer-baruth", "2025-06-29-lpp-bucharest-west"}:
            continue
        series = by_event.get(event_id, [])
        nearest = min((item["distance_m"] for item in series), default=None)
        hourly = [item for item in series if item["resolution"] == "hourly" and item["n"] >= 24]
        valid = bool(hourly or any(item["n"] >= 5 for item in series))
        candidate = any(item["candidate_z4"] for item in hourly)
        status = event_status(
            nearest_station_m=nearest if series else _nearest_without_series(event),
            has_valid_series=valid,
            candidate=candidate,
            wind=None,
            event_start_known=bool(event.event_start_utc),
        )
        primary = _primary(series)
        rows.append(
            {
                "event_id": event_id,
                "source": "gios",
                "status": status,
                "nearest_station_m": "" if nearest is None else f"{nearest:.0f}",
                "station_name": primary["station_name"] if primary else "",
                "pollutant": primary["pollutant"] if primary else "",
                "resolution": primary["resolution"] if primary else "",
                "event_robust_z": _fmt(primary["event_z"] if primary else None),
                "max_robust_z_0_24h": _fmt(primary["max_z"] if primary else None),
                "candidate_z3": _yes(any(item["candidate_z3"] for item in hourly)),
                "candidate_z4": _yes(candidate),
                "candidate_z5": _yes(any(item["candidate_z5"] for item in hourly)),
                "max_run_hours_z4": str(max((item["max_run"] for item in hourly), default=0)),
                "wind": "unavailable",
                "n_series": str(len(series)),
            }
        )
    return rows


def _nearest_without_series(event) -> float | None:
    if event.event_id == "2017-11-09-amica-wronki":
        return 44_640
    return None


def _primary(series: list[dict]) -> dict | None:
    if not series:
        return None
    hourly = [item for item in series if item["resolution"] == "hourly"]
    pool = hourly or series

    def key(item: dict) -> tuple:
        pollutant_rank = POLLUTANT_ORDER.index(item["pollutant"]) if item["pollutant"] in POLLUTANT_ORDER else 9
        z = item["max_z"] if item["max_z"] is not None else -999
        return (pollutant_rank, item["distance_m"], -z)

    return min(pool, key=key)


def _civil_date(event) -> str | None:
    if event.event_start_utc:
        moment = datetime.fromisoformat(event.event_start_utc.replace("Z", "+00:00"))
        from zoneinfo import ZoneInfo

        return moment.astimezone(ZoneInfo("Europe/Warsaw")).date().isoformat()
    if len(event.event_id) >= 10:
        return event.event_id[:10]
    return None


def _fmt(value: float | None) -> str:
    return "" if value is None else f"{value:.2f}"


def _yes(flag: bool) -> str:
    return "true" if flag else "false"


def write_summary(rows: list[dict[str, str]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0].keys()) if rows else []
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def plot_event(cache: Path, event, series: list[dict], out: Path, espi_utc: str, text_utc: str) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out.parent.mkdir(parents=True, exist_ok=True)
    chosen = [
        item
        for item in series
        if item["pollutant"] in {"PM10", "PM2.5"} and item["resolution"] in {"hourly", "daily"}
    ]
    if not chosen:
        chosen = [item for item in series if item["resolution"] == "hourly"][:2]
    if not chosen or not event.event_start_utc:
        return
    start = datetime.fromisoformat(event.event_start_utc.replace("Z", "+00:00"))
    fig, ax = plt.subplots(figsize=(10, 4.2))
    for item in chosen[:4]:
        moments = []
        values = []
        for point in item["points"]:
            moment = datetime.fromisoformat(point.observed_at_utc.replace("Z", "+00:00"))
            if start - timedelta(days=2) <= moment <= start + timedelta(days=2):
                moments.append(moment)
                values.append(point.value)
        if moments:
            ax.plot(moments, values, label=f"{item['pollutant']} {item['station_name']} ({item['resolution']})")
    _vline(ax, event.event_start_utc, "start")
    _vline(ax, text_utc, "tekst")
    _vline(ax, espi_utc, "ESPI")
    ax.set_title(event.event_id)
    ax.set_ylabel("µg/m³")
    ax.legend(fontsize=8)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(out, dpi=120)
    plt.close(fig)


def _vline(ax, stamp: str, label: str) -> None:
    if not stamp:
        return
    moment = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    ax.axvline(moment, color="black", linewidth=0.8, alpha=0.7)
    ax.text(moment, ax.get_ylim()[1], label, rotation=90, va="top", fontsize=8)
