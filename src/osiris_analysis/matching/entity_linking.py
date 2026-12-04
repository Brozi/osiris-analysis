"""Reguły linkowania tekstu do zdarzenia, aktywa i emitenta oraz jakości czasu.

Lead time w minutach liczymy tylko wtedy, gdy oba zegary mają jakość
``publication_minute``. Data bez godziny, sama data modyfikacji strony
i rozbieżne minuty publikacji nie dostają lead time.
"""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

QUALITY_PUBLICATION_MINUTE = "publication_minute"
QUALITY_LAST_MODIFIED = "last_modified"
QUALITY_DATE_ONLY = "date_only"
QUALITY_DATE_INFERRED = "date_inferred"
QUALITY_MINUTE_CONFLICT = "minute_conflict"

TEXT_QUALITIES = frozenset(
    {
        QUALITY_PUBLICATION_MINUTE,
        QUALITY_LAST_MODIFIED,
        QUALITY_DATE_ONLY,
        QUALITY_DATE_INFERRED,
    }
)

ESPI_QUALITIES = frozenset(
    {
        QUALITY_PUBLICATION_MINUTE,
        QUALITY_DATE_ONLY,
        QUALITY_DATE_INFERRED,
        QUALITY_MINUTE_CONFLICT,
    }
)

REL_BEFORE = "before"
REL_BEFORE_UPPER = "before_upper"
REL_AFTER = "after"
REL_UNKNOWN = "unknown"

AGG_YES = "yes"
AGG_UPPER = "yes_upper_bound"
AGG_UNKNOWN = "unknown"
AGG_NOT_SHOWN = "not_shown"
AGG_NA = "not_applicable"

LINK_EVENT = "event"
LINK_ASSET = "asset"
LINK_ISSUER = "issuer"
LINK_ESPI = "espi_disclosure"


def parse_utc(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def to_utc_z(moment: datetime) -> str:
    return moment.astimezone(ZoneInfo("UTC")).strftime("%Y-%m-%dT%H:%M:%SZ")


def local_instant_to_utc(local_value: str | None, tz_name: str) -> str | None:
    """Zamień lokalny znacznik z godziną na UTC. Sama data zwraca None."""
    if not local_value or len(local_value.strip()) <= 10:
        return None
    moment = datetime.fromisoformat(local_value.strip())
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=ZoneInfo(tz_name))
    return to_utc_z(moment)


def local_date(local_value: str | None) -> str | None:
    if not local_value:
        return None
    return local_value.strip()[:10]


def lead_time_minutes(
    earlier_utc: str | None,
    later_utc: str | None,
    earlier_quality: str,
    later_quality: str,
) -> int | None:
    if earlier_quality != QUALITY_PUBLICATION_MINUTE or later_quality != QUALITY_PUBLICATION_MINUTE:
        return None
    if not earlier_utc or not later_utc:
        return None
    delta = parse_utc(later_utc) - parse_utc(earlier_utc)
    return int(delta.total_seconds() // 60)


def _compare_instants(text_utc: str, espi_earlier: str, espi_later: str | None, *, upper: bool) -> str:
    later = espi_later or espi_earlier
    if parse_utc(text_utc) < parse_utc(espi_earlier) and parse_utc(text_utc) < parse_utc(later):
        return REL_BEFORE_UPPER if upper else REL_BEFORE
    if parse_utc(text_utc) > parse_utc(later):
        return REL_UNKNOWN if upper else REL_AFTER
    return REL_UNKNOWN


def _compare_dates(text_date: str, espi_date: str, *, upper: bool) -> str:
    if text_date < espi_date:
        return REL_BEFORE_UPPER if upper else REL_BEFORE
    if text_date > espi_date:
        return REL_UNKNOWN if upper else REL_AFTER
    return REL_UNKNOWN


def relation_to_espi(
    *,
    text_quality: str,
    text_utc: str | None,
    text_date: str | None,
    espi_quality: str,
    espi_utc: str | None,
    espi_utc_alternate: str | None,
    espi_date: str | None,
) -> str:
    """Czy ten tekst jest wcześniejszy niż ESPI.

    ``before_upper`` oznacza, że znamy tylko czas modyfikacji strony i ten czas
    jest wcześniejszy niż ESPI (tekst istniał najpóźniej wtedy).
    """
    upper = text_quality == QUALITY_LAST_MODIFIED
    if espi_quality == QUALITY_MINUTE_CONFLICT:
        if not espi_utc or not espi_utc_alternate:
            return REL_UNKNOWN
        earlier, later = sorted((espi_utc, espi_utc_alternate))
        if text_utc:
            return _compare_instants(text_utc, earlier, later, upper=upper)
        if text_date and espi_date:
            return _compare_dates(text_date, espi_date, upper=upper)
        return REL_UNKNOWN

    if espi_quality == QUALITY_PUBLICATION_MINUTE and espi_utc:
        if text_utc:
            return _compare_instants(text_utc, espi_utc, None, upper=upper)
        if text_date and espi_date:
            return _compare_dates(text_date, espi_date, upper=upper)
        return REL_UNKNOWN

    if espi_quality in {QUALITY_DATE_ONLY, QUALITY_DATE_INFERRED} and espi_date and text_date:
        return _compare_dates(text_date, espi_date, upper=upper)
    return REL_UNKNOWN


def aggregate_before(relations: list[str]) -> str:
    """Zbiorczy werdykt dla jednego rodzaju linku. Pusta lista = brak w zestawie."""
    if any(item == REL_BEFORE for item in relations):
        return AGG_YES
    if any(item == REL_BEFORE_UPPER for item in relations):
        return AGG_UPPER
    if any(item == REL_UNKNOWN for item in relations):
        return AGG_UNKNOWN
    if relations:
        return AGG_NOT_SHOWN
    return AGG_NOT_SHOWN


def strongest_link(identifies_issuer: bool, identifies_asset: bool, identifies_event: bool) -> str | None:
    if identifies_issuer:
        return LINK_ISSUER
    if identifies_asset:
        return LINK_ASSET
    if identifies_event:
        return LINK_EVENT
    return None
