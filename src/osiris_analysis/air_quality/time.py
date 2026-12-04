"""Konwersja czasu pomiarów jakości powietrza.

Archiwum GIOŚ podaje wyniki jednogodzinne w UTC+01:00 (CET) przez cały rok,
także latem. To nie jest Europe/Warsaw. EEA dla danych godzinowych też bywa
w UTC+01; strefę bierzemy z metadanych stacji, nie z kraju.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

CET = timezone(timedelta(hours=1), name="CET")

GIOS_ARCHIVE_CLOCK = "UTC+01_year_round"
EEA_HOURLY_DEFAULT_CLOCK = "UTC+01_year_round"


def gios_archive_to_utc(source_timestamp: str) -> str:
    """Interpretuj naiwny znacznik archiwum GIOŚ jako CET i zwróć UTC."""
    moment = _naive(source_timestamp).replace(tzinfo=CET)
    return _utc_z(moment)


def warsaw_civil_to_utc(local_timestamp: str) -> str:
    """Czas cywilny Polski (CET/CEST). Służy do testu różnicy wobec archiwum GIOŚ."""
    moment = _naive(local_timestamp).replace(tzinfo=ZoneInfo("Europe/Warsaw"))
    return _utc_z(moment)


def fixed_offset_to_utc(source_timestamp: str, offset_hours: int) -> str:
    moment = _naive(source_timestamp).replace(tzinfo=timezone(timedelta(hours=offset_hours)))
    return _utc_z(moment)


def eea_timezone_to_offset_hours(timezone_uri: str | None) -> int | None:
    """Wyciągnij stałe przesunięcie z URI w rodzaju .../timezone/UTC+01."""
    if not timezone_uri:
        return None
    token = timezone_uri.rstrip("/").split("/")[-1].upper().replace(" ", "")
    if token in {"UTC", "UTC+00", "UTC+0"}:
        return 0
    if token.startswith("UTC+") and token[4:].isdigit():
        return int(token[4:])
    if token.startswith("UTC-") and token[4:].isdigit():
        return -int(token[4:])
    return None


def source_clock_to_utc(source_timestamp: str, *, offset_hours: int) -> str:
    return fixed_offset_to_utc(source_timestamp, offset_hours)


def _naive(value: str) -> datetime:
    text = value.strip().replace("T", " ")
    if len(text) == 16:
        text += ":00"
    return datetime.fromisoformat(text)


def _utc_z(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
