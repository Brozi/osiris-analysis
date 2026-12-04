from pathlib import Path

from osiris_analysis.config_loader import load_historical_events

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "historical_events.yaml"

EXPECTED_IDS = {
    "2024-05-12-mirbud-marywilska44",
    "2025-07-20-anser-sochaczew",
    "2023-08-20-debica-factory",
    "2022-10-20-tarczynski-ujezdziec",
    "2019-01-04-pfleiderer-baruth",
    "2025-06-18-wielton-wielun",
    "2026-02-27-agromet-luban",
    "2017-11-09-amica-wronki",
    "2020-07-21-stelmet-zielona-gora",
    "2025-06-29-lpp-bucharest-west",
}


def test_ten_events_in_yaml():
    events = load_historical_events(CONFIG)
    assert len(events) == 10
    assert {e.event_id for e in events} == EXPECTED_IDS


def test_anser_excluded_from_espi_benchmark():
    events = load_historical_events(CONFIG)
    anser = next(e for e in events if e.event_id.endswith("anser-sochaczew"))
    assert anser.include_in_espi_lead_time is False