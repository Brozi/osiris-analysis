from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class EventTimePrecision(str, Enum):
    DATE = "date"
    APPROXIMATE = "approximate"
    DATETIME = "datetime"


@dataclass(frozen=True, slots=True)
class HistoricalEvent:
    """Ujednolicony rekord zdarzenia pożarowego (bez wymuszania wypełnienia nieznanych pól)."""

    event_id: str
    asset_id: str
    company: str
    ticker: Optional[str]
    asset_name: str
    latitude: float
    longitude: float
    event_start_utc: Optional[str]
    event_end_utc: Optional[str]
    containment_utc: Optional[str]
    first_local_text_utc: Optional[str]
    first_official_psp_utc: Optional[str]
    first_national_media_utc: Optional[str]
    first_company_web_utc: Optional[str]
    first_espi_utc: Optional[str]
    fire_type: Optional[str]
    indoor_outdoor: Optional[str]
    roof_breached: Optional[bool]
    event_time_precision: EventTimePrecision
    notes: Optional[str] = None
    include_in_espi_lead_time: bool = True