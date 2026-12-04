"""Złóż CSV, wykresy i raport etapu 3 z lokalnego cache pomiarów."""

from __future__ import annotations

import csv
import json
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

from osiris_analysis.air_quality.anomaly import HourlyPoint, daily_anomaly, hourly_anomaly
from osiris_analysis.air_quality.status import (
    STATUS_NEGATIVE_VALID,
    STATUS_NO_NEARBY,
    STATUS_POSITIVE_WIND_UNKNOWN,
    STATUS_UNAVAILABLE,
)
from osiris_analysis.air_quality.summarize import series_points
from osiris_analysis.air_quality.time import fixed_offset_to_utc
from osiris_analysis.config_loader import load_historical_events

EEA_CLOCK_HOURS = 1
FIELDS = (
    "event_id",
    "source",
    "status",
    "nearest_station_m",
    "nearest_station",
    "trigger_station",
    "trigger_distance_m",
    "trigger_pollutant",
    "trigger_max_z",
    "trigger_run_hours",
    "candidate_z3",
    "candidate_z4",
    "candidate_z5",
    "wind",
    "notes",
)


def _repo() -> Path:
    return Path(__file__).resolve().parents[3]


def _parse(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _fmt(value: float | None) -> str:
    return "" if value is None else f"{value:.2f}"


def _load_text_clocks(path: Path) -> dict[str, dict[str, str]]:
    with path.open(encoding="utf-8") as handle:
        return {row["event_id"]: row for row in csv.DictReader(handle)}


def _gios_rows(cache: Path, events) -> tuple[list[dict[str, str]], dict[str, list[dict]]]:
    manifest = json.loads((cache / "manifest.json").read_text(encoding="utf-8"))
    by_event: dict[str, list[dict]] = {event.event_id: [] for event in events}
    for item in manifest:
        resolution, points = series_points(
            json.loads((cache / "series" / f"{item['sensor_id']}.json").read_text(encoding="utf-8"))
        )
        for event_id, distance in item["distance_m"].items():
            event = next(event for event in events if event.event_id == event_id)
            if resolution == "daily" or not event.event_start_utc:
                day = event.event_start_utc[:10] if event.event_start_utc else event.event_id[:10]
                stats = daily_anomaly(points, event_date=day)
            else:
                stats = hourly_anomaly(points, event_start_utc=event.event_start_utc)
            by_event[event_id].append(
                {
                    "station": item["station_name"],
                    "pollutant": item["pollutant"],
                    "distance_m": float(distance),
                    "resolution": resolution,
                    "points": points,
                    "stats": stats,
                    "n": len(points),
                }
            )
    rows = []
    for event in events:
        if event.event_id in {"2019-01-04-pfleiderer-baruth", "2025-06-29-lpp-bucharest-west"}:
            continue
        rows.append(_event_row(event, by_event[event.event_id], "gios"))
    return rows, by_event


def _event_row(event, series: list[dict], source: str) -> dict[str, str]:
    usable = [item for item in series if item["n"] >= 5 and item["resolution"] in {"hourly", "daily"}]
    hourly = [item for item in usable if item["resolution"] == "hourly"]
    nearest_pool = hourly or usable
    nearest = min(nearest_pool, key=lambda item: item["distance_m"]) if nearest_pool else None
    triggers = [
        item
        for item in usable
        if item["resolution"] == "hourly" and item["stats"].candidate_z4 and item["distance_m"] <= 25_000
    ]
    trigger = min(triggers, key=lambda item: item["distance_m"]) if triggers else None
    if nearest is None or nearest["distance_m"] > 25_000:
        status = STATUS_NO_NEARBY
        notes = "Brak stacji GIOŚ z listy działających stacji w promieniu 25 km."
        if event.event_id == "2017-11-09-amica-wronki":
            notes = "Najbliższa działająca stacja na liście GIOŚ to Poznań, około 45 km. API nie zwraca stacji zamkniętych."
    elif any(item["stats"].candidate_z4 for item in triggers):
        status = STATUS_POSITIVE_WIND_UNKNOWN
        notes = "Próg z>=4 przez co najmniej 2 godziny. Brak pomiaru wiatru, więc nie wiadomo, czy stacja była po zawietrznej."
    elif not hourly:
        status = STATUS_NEGATIVE_VALID
        notes = "Jest stacja i pomiar, ale tylko dobowy. Test dwóch kolejnych godzin nie jest wykonalny. To nie jest brak stacji."
    elif nearest["stats"].event_robust_z is None and nearest["stats"].max_robust_z_0_24h is None:
        status = "not_scored_short_baseline"
        notes = "Pomiary są, ale w danej godzinie doby jest mniej niż 5 dni kontrolnych. Progu nie stosowano."
    else:
        status = STATUS_NEGATIVE_VALID
        notes = "Stacja w 25 km ma pomiary, a próg z>=4 przez 2 godziny nie wypadł."
    return {
        "event_id": event.event_id,
        "source": source,
        "status": status,
        "nearest_station_m": "" if nearest is None else f"{nearest['distance_m']:.0f}",
        "nearest_station": "" if nearest is None else nearest["station"],
        "trigger_station": "" if trigger is None else trigger["station"],
        "trigger_distance_m": "" if trigger is None else f"{trigger['distance_m']:.0f}",
        "trigger_pollutant": "" if trigger is None else trigger["pollutant"],
        "trigger_max_z": _fmt(None if trigger is None else trigger["stats"].max_robust_z_0_24h),
        "trigger_run_hours": "" if trigger is None else str(trigger["stats"].max_run_hours_at_4),
        "candidate_z3": "true" if any(item["stats"].candidate_z3 and item["resolution"] == "hourly" for item in usable) else "false",
        "candidate_z4": "true" if trigger is not None else "false",
        "candidate_z5": "true" if any(item["stats"].candidate_z5 and item["resolution"] == "hourly" for item in usable) else "false",
        "wind": "unavailable",
        "notes": notes,
    }


def _eea_pfleiderer(eea_dir: Path) -> tuple[dict[str, str], list[dict]]:
    series = []
    for pollutant, filename in (("PM10", "DEBB109_PM10.parquet"), ("PM2.5", "DEBB109_PM25.parquet"), ("NO2", "DEBB109_NO2.parquet")):
        frame = pd.read_parquet(eea_dir / filename)
        frame = frame[(frame["Validity"] == 1) & (frame["Value"].astype(float) > -100)]
        frame = frame[(frame["Start"] >= "2018-12-20") & (frame["Start"] <= "2019-01-15")]
        points = [
            HourlyPoint(fixed_offset_to_utc(str(row.Start)[:19], EEA_CLOCK_HOURS), float(row.Value))
            for _, row in frame.iterrows()
        ]
        stats = hourly_anomaly(points, event_start_utc="2019-01-04T22:38:00Z")
        series.append(
            {
                "station": "DEBB109 Luckenwalde",
                "pollutant": pollutant,
                "distance_m": 23400.0,
                "resolution": "hourly",
                "points": points,
                "stats": stats,
                "n": len(points),
            }
        )
    row = {
        "event_id": "2019-01-04-pfleiderer-baruth",
        "source": "eea",
        "status": "not_scored_short_baseline",
        "nearest_station_m": "23400",
        "nearest_station": "DEBB109 Luckenwalde",
        "trigger_station": "",
        "trigger_distance_m": "",
        "trigger_pollutant": "",
        "trigger_max_z": "",
        "trigger_run_hours": "",
        "candidate_z3": "false",
        "candidate_z4": "false",
        "candidate_z5": "false",
        "wind": "unavailable",
        "notes": "UBA: najbliższa stacja czynna 4 stycznia 2019 to Luckenwalde, 23,4 km, od 2019-01-01. W godzinie pożaru są 3 dni kontrolne, próg wymaga 5. Bliżej niż 10 km stacji nie ma. Zegar EEA: UTC+01.",
    }
    return row, series


def _lpp_row() -> dict[str, str]:
    return {
        "event_id": "2025-06-29-lpp-bucharest-west",
        "source": "eea",
        "status": STATUS_UNAVAILABLE,
        "nearest_station_m": "",
        "nearest_station": "",
        "trigger_station": "",
        "trigger_distance_m": "",
        "trigger_pollutant": "",
        "trigger_max_z": "",
        "trigger_run_hours": "",
        "candidate_z3": "false",
        "candidate_z4": "false",
        "candidate_z5": "false",
        "wind": "unavailable",
        "notes": "Metadane EEA mają puste współrzędne, a usługa ze współrzędnymi stacji zwróciła 503. Odległości nie uzupełniano. To nie jest wynik ujemny.",
    }


def _write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def _plot(event, series: list[dict], clocks: dict[str, str], out: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    if not event.event_start_utc:
        return
    start = _parse(event.event_start_utc)
    pool = [item for item in series if item["n"] >= 5 and item["distance_m"] <= 25_000]
    chosen = []
    for pollutant in ("PM10", "PM2.5"):
        hits = [item for item in pool if item["pollutant"] == pollutant]
        if hits:
            chosen.append(min(hits, key=lambda item: item["distance_m"]))
    triggers = [item for item in pool if item["resolution"] == "hourly" and item["stats"].candidate_z4]
    if triggers:
        trigger = min(triggers, key=lambda item: item["distance_m"])
        if trigger not in chosen:
            chosen.append(trigger)
    if not chosen:
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(10.5, 4.4))
    for item in chosen:
        moments, values = [], []
        for point in item["points"]:
            moment = _parse(point.observed_at_utc)
            if start - timedelta(days=2) <= moment <= start + timedelta(days=2):
                moments.append(moment)
                values.append(point.value)
        if moments:
            ax.plot(moments, values, label=f"{item['pollutant']} {item['station']}")
    if chosen:
        _plot_baseline(ax, chosen[0]["points"], start, chosen[0]["station"])
    for stamp, label in (
        (event.event_start_utc, "start"),
        (clocks.get("first_event_text_utc", ""), "tekst"),
        (clocks.get("espi_utc", ""), "ESPI"),
    ):
        if stamp:
            ax.axvline(_parse(stamp), color="black", linewidth=0.7, alpha=0.55)
            top = ax.get_ylim()[1]
            ax.text(_parse(stamp), top, label, rotation=90, va="top", fontsize=8)
    ax.set_title(event.event_id)
    ax.set_ylabel("µg/m³")
    ax.legend(fontsize=7, loc="upper left")
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(out, dpi=120)
    plt.close(fig)


def _plot_baseline(ax, points: list[HourlyPoint], start: datetime, station: str) -> None:
    from collections import defaultdict

    buckets: dict[int, list[float]] = defaultdict(list)
    for point in points:
        moment = _parse(point.observed_at_utc)
        if start - timedelta(days=14) <= moment < start:
            buckets[moment.hour].append(point.value)
    hours, medians, thresholds = [], [], []
    cursor = start - timedelta(days=1)
    while cursor <= start + timedelta(days=1):
        sample = buckets.get(cursor.hour, [])
        if len(sample) >= 5:
            center = sorted(sample)[len(sample) // 2]
            mad = sorted(abs(value - center) for value in sample)[len(sample) // 2]
            hours.append(cursor)
            medians.append(center)
            thresholds.append(center + (4 / 0.6745) * mad if mad else center)
        cursor += timedelta(hours=1)
    if hours:
        ax.plot(hours, medians, color="gray", linewidth=0.8, linestyle="--", label=f"mediana kontrolna, {station}")
        ax.plot(hours, thresholds, color="gray", linewidth=0.6, linestyle=":", label=f"próg z=4, {station}")


def render_report(rows: list[dict[str, str]]) -> str:
    def count(status: str) -> int:
        return sum(row["status"] == status for row in rows)

    lines = [
        "# Etap 3 — jakość powietrza",
        "",
        "Te same 10 zdarzeń. GIOŚ dla Polski, EEA i katalog UBA dla Baruth. Wiatru na wybranych stanowiskach nie było, więc żaden przypadek nie jest `positive_downwind`.",
        "",
        "Archiwum GIOŚ jest w UTC+01 przez cały rok, także latem. Test: 12 maja 2024, 15:00 w pliku GIOŚ to 14:00 UTC, a nie 13:00 UTC jak w Europe/Warsaw. Godzinowe dane EEA dla Luckenwalde też są w UTC+01.",
        "",
        "Kandydat, zgodnie z progiem wstępnym: robust z >= 4 oraz co najmniej dwie kolejne godziny, w oknie 0–24 h od startu i w promieniu 25 km. Progi 3, 4 i 5 są w CSV. Dni kontrolne to 14 dób przed startem, ta sama godzina. Przy mniej niż pięciu wartościach w tej godzinie z-score nie jest liczony.",
        "",
        f"Statusy: positive_wind_unknown {count(STATUS_POSITIVE_WIND_UNKNOWN)}, negative_with_valid_station {count(STATUS_NEGATIVE_VALID)}, no_nearby_station {count(STATUS_NO_NEARBY)}, source_unavailable {count(STATUS_UNAVAILABLE)}, not_scored_short_baseline {count('not_scored_short_baseline')}.",
        "",
        "| Zdarzenie | Status | Najbliższa stacja | Co przekroczyło próg 4 |",
        "| --- | --- | --- | --- |",
    ]
    for row in rows:
        trigger = "—"
        if row["trigger_station"]:
            trigger = f"{row['trigger_pollutant']} {row['trigger_station']} ({row['trigger_distance_m']} m, z={row['trigger_max_z']}, {row['trigger_run_hours']} h)"
        nearest = row["nearest_station"] or "—"
        if row["nearest_station_m"]:
            nearest = f"{nearest}, {row['nearest_station_m']} m"
        lines.append(f"| `{row['event_id']}` | {row['status']} | {nearest} | {trigger} |")
    lines.extend(
        [
            "",
            "Marywilska: PM2.5 na Tołstoja (6,6 km) podnosi się od 02:00 UTC, czyli około pół godziny po alarmie i przed ESPI. NO2 na Kondratowicza (4,0 km) przekracza próg wieczorem, też przed ESPI o 21:59 czasu lokalnego. Najbliższy PM10 na Kondratowicza progu dwóch godzin nie łamie. Wiatru brak.",
            "",
            "Agromet: stacja w Lubaniu, 1,5 km, nie przekracza z=3. Próg 4 wypada w Czerniawie, 23,4 km, przy stężeniu PM10 około 21–26 µg/m³. To jest kandydat reguły, nie przypisanie dymu do malarni.",
            "",
            "Dębica, 2,3 km: z dochodzi do około 3,7–3,9, więc próg 3 pada, a próg 4 nie. Wieluń ma tylko PM10 dobowe, z doby zdarzenia około 0,2. Anser, Tarczyński i Stelmet mają stację w 25 km i nie łamią progu 4.",
            "",
            "Amica: brak stacji w 25 km na liście działających stacji. Pfleiderer: Luckenwalde 23,4 km, stacja ruszyła 1 stycznia 2019, więc baseline jest za krótki. LPP: bez współrzędnych stacji rumuńskich nie liczono odległości.",
            "",
            "Surowe JSON GIOŚ i parquet EEA są na storage zespołu, nie w git.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    root = _repo()
    events = load_historical_events(root / "config" / "historical_events.yaml")
    clocks = _load_text_clocks(root / "results" / "text_event_summary.csv")
    rows, by_event = _gios_rows(Path("/tmp/osiris-aq/gios"), events)
    pfleiderer, pfleiderer_series = _eea_pfleiderer(Path("/tmp/osiris-aq/eea"))
    rows.append(pfleiderer)
    rows.append(_lpp_row())
    order = [event.event_id for event in events]
    rows.sort(key=lambda row: order.index(row["event_id"]))
    _write_csv(root / "results" / "air_quality_event_summary.csv", rows)
    plot_dir = root / "reports" / "air_quality_event_plots"
    by_event["2019-01-04-pfleiderer-baruth"] = pfleiderer_series
    for event in events:
        _plot(
            event,
            by_event.get(event.event_id, []),
            clocks.get(event.event_id, {}),
            plot_dir / f"{event.event_id}.png",
        )
    report = root / "reports" / "historical_multisource_experiment_etap3.md"
    report.write_text(render_report(rows), encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
