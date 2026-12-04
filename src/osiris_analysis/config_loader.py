from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from osiris_analysis.models.event import EventTimePrecision, HistoricalEvent


def load_historical_events(path: Path) -> list[HistoricalEvent]:
    with path.open(encoding="utf-8") as fh:
        doc: dict[str, Any] = yaml.safe_load(fh)
    events: list[HistoricalEvent] = []
    for raw in doc["events"]:
        benchmark = raw.get("benchmark") or {}
        precision = EventTimePrecision(raw["event_time_precision"])
        events.append(
            HistoricalEvent(
                event_id=raw["event_id"],
                asset_id=raw["asset_id"],
                company=raw["company"],
                ticker=raw.get("ticker"),
                asset_name=raw["asset_name"],
                latitude=float(raw["latitude"]),
                longitude=float(raw["longitude"]),
                event_start_utc=raw.get("event_start_utc"),
                event_end_utc=raw.get("event_end_utc"),
                containment_utc=raw.get("containment_utc"),
                first_local_text_utc=raw.get("first_local_text_utc"),
                first_official_psp_utc=raw.get("first_official_psp_utc"),
                first_national_media_utc=raw.get("first_national_media_utc"),
                first_company_web_utc=raw.get("first_company_web_utc"),
                first_espi_utc=raw.get("first_espi_utc"),
                fire_type=raw.get("fire_type"),
                indoor_outdoor=raw.get("indoor_outdoor"),
                roof_breached=raw.get("roof_breached"),
                event_time_precision=precision,
                notes=raw.get("notes"),
                include_in_espi_lead_time=bool(benchmark.get("include_in_espi_lead_time", True)),
            )
        )
    return events