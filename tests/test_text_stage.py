from pathlib import Path

from osiris_analysis.analysis.text_summary import load_text_observations, summarize_events
from osiris_analysis.config_loader import load_historical_events
from osiris_analysis.matching.entity_linking import (
    lead_time_minutes,
    local_instant_to_utc,
)
from osiris_analysis.sources.text_local import TextLocalAdapter

ROOT = Path(__file__).resolve().parents[1]
EVENTS = ROOT / "config" / "historical_events.yaml"


def _summary():
    events = load_historical_events(EVENTS)
    rows = load_text_observations(ROOT / "data" / "curated" / "text_sources.yaml")
    return {row["event_id"]: row for row in summarize_events(events, rows)}


def test_local_clocks_convert_with_the_right_offset():
    assert local_instant_to_utc("2024-05-12T09:44:00", "Europe/Warsaw") == "2024-05-12T07:44:00Z"
    assert local_instant_to_utc("2022-10-21T09:05:00", "Europe/Warsaw") == "2022-10-21T07:05:00Z"
    assert local_instant_to_utc("2026-03-02T14:33:00", "Europe/Warsaw") == "2026-03-02T13:33:00Z"
    assert local_instant_to_utc("2019-01-07T18:15:00", "Europe/Berlin") == "2019-01-07T17:15:00Z"
    assert local_instant_to_utc("2025-06-29T17:56:00", "Europe/Bucharest") == "2025-06-29T14:56:00Z"
    assert local_instant_to_utc("2017-11-09", "Europe/Warsaw") is None


def test_lead_time_requires_two_publication_clocks():
    assert lead_time_minutes(
        "2022-10-20T18:07:00Z",
        "2022-10-21T07:05:00Z",
        "publication_minute",
        "publication_minute",
    ) == 778
    assert lead_time_minutes(
        "2026-02-27T19:01:00Z",
        "2026-03-02T13:33:00Z",
        "publication_minute",
        "minute_conflict",
    ) is None
    assert lead_time_minutes(
        "2025-06-18T00:00:00Z",
        "2025-06-18T08:40:00Z",
        "date_only",
        "publication_minute",
    ) is None
    assert lead_time_minutes(
        "2024-05-12T12:28:00Z",
        "2024-05-12T19:59:00Z",
        "last_modified",
        "publication_minute",
    ) is None


def test_lpp_park_mention_is_not_an_issuer_link():
    summary = _summary()
    lpp = summary["2025-06-29-lpp-bucharest-west"]
    assert lpp["first_asset_link_source"] == "lpp-gandul-20250629"
    assert lpp["first_issuer_link_source"] == "lpp-economica-lpp-20250629"
    assert lpp["asset_link_before_espi"] == "yes"
    assert lpp["issuer_link_before_espi"] == "yes"
    assert lpp["asset_lead_time_minutes"] == "1412"
    assert lpp["issuer_lead_time_minutes"] == "1397"


def test_agromet_names_the_plant_before_it_names_hydrotor():
    row = _summary()["2026-02-27-agromet-luban"]
    assert row["first_asset_link_source"] == "agromet-eluban-20260227"
    assert row["first_issuer_link_source"] == ""
    assert row["asset_link_before_espi"] == "yes"
    assert row["issuer_link_before_espi"] == "not_shown"
    assert row["asset_lead_time_minutes"] == ""
    assert row["issuer_lead_time_minutes"] == ""


def test_same_day_without_a_clock_stays_unknown():
    row = _summary()["2025-06-18-wielton-wielun"]
    assert row["text_before_espi"] == "unknown"
    assert row["issuer_link_before_espi"] == "unknown"
    assert row["issuer_lead_time_minutes"] == ""


def test_debica_calendar_lead_has_no_minutes():
    row = _summary()["2023-08-20-debica-factory"]
    assert row["espi_comparability"] == "date_only"
    assert row["issuer_link_before_espi"] == "yes"
    assert row["issuer_lead_time_minutes"] == ""


def test_cases_without_comparable_espi_are_not_scored():
    summary = _summary()
    assert summary["2019-01-04-pfleiderer-baruth"]["text_before_espi"] == "not_applicable"
    assert summary["2017-11-09-amica-wronki"]["issuer_link_before_espi"] == "not_applicable"
    assert summary["2020-07-21-stelmet-zielona-gora"]["espi_comparability"] == "not_located"
    assert summary["2025-07-20-anser-sochaczew"]["espi_comparability"] == "excluded"
    assert summary["2025-07-20-anser-sochaczew"]["issuer_lead_time_minutes"] == ""


def test_tarczynski_and_marywilska_minute_leads():
    summary = _summary()
    tarczynski = summary["2022-10-20-tarczynski-ujezdziec"]
    marywilska = summary["2024-05-12-mirbud-marywilska44"]
    assert tarczynski["issuer_lead_time_minutes"] == "778"
    assert marywilska["asset_lead_time_minutes"] == "735"
    assert marywilska["issuer_link_before_espi"] == "yes_upper_bound"
    assert marywilska["issuer_lead_time_minutes"] == ""


def test_adapter_keeps_issuer_and_asset_flags():
    events = load_historical_events(EVENTS)
    lpp = next(event for event in events if event.event_id.endswith("lpp-bucharest-west"))
    rows = list(TextLocalAdapter(ROOT / "data" / "curated" / "text_sources.yaml").fetch_observations(lpp))
    gandul = next(row for row in rows if row.observation_id == "lpp-gandul-20250629")
    assert gandul.attributes["identifies_asset"] is True
    assert gandul.attributes["identifies_issuer"] is False
    assert gandul.entity_link_type == "asset"
