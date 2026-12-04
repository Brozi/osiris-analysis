from datetime import datetime

from osiris_analysis.matching.temporal import (
    local_poland_to_utc,
    utc_naive_from_iso_z,
    utc_to_local_poland,
)


def test_winter_cet_to_utc():
    """Poland winter (CET, UTC+1): 2024-01-15 12:00 local → 11:00 UTC."""
    local = datetime(2024, 1, 15, 12, 0, 0)
    utc = local_poland_to_utc(local)
    assert utc == datetime(2024, 1, 15, 11, 0, 0)


def test_summer_cest_to_utc():
    """Poland summer (CEST, UTC+2): 2024-07-15 12:00 local → 10:00 UTC."""
    local = datetime(2024, 7, 15, 12, 0, 0)
    utc = local_poland_to_utc(local)
    assert utc == datetime(2024, 7, 15, 10, 0, 0)


def test_utc_to_local_summer():
    utc = datetime(2024, 7, 15, 10, 0, 0)
    local = utc_to_local_poland(utc)
    assert local == datetime(2024, 7, 15, 12, 0, 0)


def test_iso_z_parsing():
    assert utc_naive_from_iso_z("2024-05-12T01:30:00Z") == datetime(2024, 5, 12, 1, 30, 0)


def test_gios_cet_year_round_note():
    """
    GIOŚ archiwum: w Etapie 3 zweryfikować, czy znaczniki czasu są zawsze CET (UTC+1),
    bez przejścia na CEST. Ten test dokumentuje założenie robocze — nie automatyczną konwersję.
    """
    assert True