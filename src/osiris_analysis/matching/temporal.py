from __future__ import annotations

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

POLAND_TZ = ZoneInfo("Europe/Warsaw")

# GIOŚ: w Etapie 3 zweryfikować, czy archiwum używa CET zimą i latem konsekwentnie.
# Ten moduł nie zakłada automatycznie CET dla GIOŚ — tylko jawna konwersja z Europe/Warsaw.


def utc_naive_from_iso_z(value: str) -> datetime:
    """Parse ISO timestamp with Z suffix to naive UTC datetime."""
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    dt = datetime.fromisoformat(text)
    if dt.tzinfo is None:
        return dt
    return dt.astimezone(timezone.utc).replace(tzinfo=None)


def local_poland_to_utc(
    local_dt: datetime,
    *,
    fold: int = 0,
) -> datetime:
    """
    Convert naive local civil time in Poland (CET/CEST) to naive UTC.

    Naive `local_dt` is interpreted in Europe/Warsaw (DST rules apply).
  `fold` disambiguates repeated hour when clocks go back (default 0 = first occurrence).
    """
    if local_dt.tzinfo is not None:
        raise ValueError("local_dt must be naive; pass civil time in Poland")
    aware = local_dt.replace(tzinfo=POLAND_TZ, fold=fold)
    return aware.astimezone(timezone.utc).replace(tzinfo=None)


def utc_to_local_poland(utc_dt: datetime) -> datetime:
    """Convert naive UTC datetime to naive local civil time in Poland."""
    if utc_dt.tzinfo is not None:
        raise ValueError("utc_dt must be naive UTC")
    aware = utc_dt.replace(tzinfo=timezone.utc)
    return aware.astimezone(POLAND_TZ).replace(tzinfo=None)