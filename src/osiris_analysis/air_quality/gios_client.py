"""Pobieranie archiwum GIOŚ z limitem usługi (około 2 żądań na minutę)."""

from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://api.gios.gov.pl/pjp-api/v1/rest"
WANTED = {"PM10", "PM2.5", "NO2", "SO2", "CO"}
USER_AGENT = "osiris-analysis-stage3"


def get_json(url: str, params: dict | None = None, pause_s: float = 0) -> dict:
    if pause_s:
        time.sleep(pause_s)
    if params:
        url = url + "?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/ld+json"})
    with urllib.request.urlopen(request, timeout=90) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_sensors(station_id: int, cache: Path) -> list[dict]:
    path = cache / "sensors" / f"{station_id}.json"
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = get_json(f"{API}/station/sensors/{station_id}", pause_s=8)
    rows = payload.get("Lista stanowisk pomiarowych dla podanej stacji") or []
    path.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    return rows


def fetch_sensor_series(sensor_id: int, date_from: str, date_to: str, cache: Path) -> list[dict]:
    path = cache / "series" / f"{sensor_id}.json"
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    path.parent.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    page = 0
    total_pages = 1
    while page < total_pages:
        payload = get_json(
            f"{API}/archivalData/getDataBySensor/{sensor_id}",
            {
                "dateFrom": date_from,
                "dateTo": date_to,
                "size": 1000,
                "page": page,
            },
            pause_s=31,
        )
        rows.extend(payload.get("Lista archiwalnych wyników pomiarów") or [])
        total_pages = int(payload.get("totalPages") or 1)
        page += 1
    path.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    return rows


def wanted_sensors(rows: list[dict]) -> list[dict]:
    return [row for row in rows if row.get("Wskaźnik - kod") in WANTED]
