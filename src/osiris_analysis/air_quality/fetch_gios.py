"""Pobierz serie GIOŚ dla stacji w promieniu 25 km od polskich zdarzeń."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from osiris_analysis.air_quality.gios_client import fetch_sensor_series, fetch_sensors, wanted_sensors
from osiris_analysis.config_loader import load_historical_events
from osiris_analysis.matching.spatial import haversine_m

EEA_EVENT_IDS = {
    "2019-01-04-pfleiderer-baruth",
    "2025-06-29-lpp-bucharest-west",
}
NEARBY_M = 25_000


def _repo() -> Path:
    return Path(__file__).resolve().parents[3]


def select_stations(stations: list[dict], events) -> list[dict]:
    chosen: dict[int, dict] = {}
    for event in events:
        if event.event_id in EEA_EVENT_IDS:
            continue
        for station in stations:
            distance = haversine_m(
                event.latitude,
                event.longitude,
                float(station["WGS84 φ N"]),
                float(station["WGS84 λ E"]),
            )
            if distance > NEARBY_M:
                continue
            station_id = int(station["Identyfikator stacji"])
            slot = chosen.setdefault(
                station_id,
                {"station": station, "distance_m": {}, "windows": []},
            )
            slot["distance_m"][event.event_id] = round(distance, 1)
            slot["windows"].append(_window(event))
    return list(chosen.values())


def _window(event) -> tuple[str, str]:
    if event.event_start_utc:
        moment = datetime.fromisoformat(event.event_start_utc.replace("Z", "+00:00"))
        day = moment.astimezone(ZoneInfo("Europe/Warsaw")).date()
    else:
        day = datetime.fromisoformat(event.event_id[:10]).date()
    start = day - timedelta(days=15)
    end = day + timedelta(days=8)
    return f"{start.isoformat()} 00:00", f"{end.isoformat()} 23:00"


def _union_window(windows: list[tuple[str, str]]) -> tuple[str, str]:
    return min(item[0] for item in windows), max(item[1] for item in windows)


def main(cache: Path, stations_path: Path) -> None:
    stations = json.loads(stations_path.read_text(encoding="utf-8"))["Lista stacji pomiarowych"]
    events = load_historical_events(_repo() / "config" / "historical_events.yaml")
    selected = select_stations(stations, events)
    manifest = []
    print(f"stations {len(selected)}", flush=True)
    for item in selected:
        station = item["station"]
        station_id = int(station["Identyfikator stacji"])
        sensors = wanted_sensors(fetch_sensors(station_id, cache))
        date_from, date_to = _union_window(item["windows"])
        print(f"station {station_id} {station['Nazwa stacji']} sensors {len(sensors)}", flush=True)
        for sensor in sensors:
            sensor_id = int(sensor["Identyfikator stanowiska"])
            rows = fetch_sensor_series(sensor_id, date_from, date_to, cache)
            manifest.append(
                {
                    "station_id": station_id,
                    "station_name": station["Nazwa stacji"],
                    "sensor_id": sensor_id,
                    "pollutant": sensor.get("Wskaźnik - kod"),
                    "n": len(rows),
                    "date_from": date_from,
                    "date_to": date_to,
                    "distance_m": item["distance_m"],
                }
            )
            print(f"  sensor {sensor_id} {sensor.get('Wskaźnik - kod')} n={len(rows)}", flush=True)
    (cache / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"manifest {cache / 'manifest.json'}", flush=True)


if __name__ == "__main__":
    main(Path("/tmp/osiris-aq/gios"), Path("/tmp/osiris-aq/gios-stations-p0.json"))
