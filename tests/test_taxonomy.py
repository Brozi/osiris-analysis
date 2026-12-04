from osiris_analysis.taxonomy import (
    ALL_MATCH_STATUSES,
    MISSING_DATA_STATUSES,
    STATUS_POSITIVE,
    STATUS_SOURCE_NOT_AVAILABLE_FOR_EVENT_DATE,
)


def test_missing_data_statuses_are_disjoint_from_positive():
    assert STATUS_POSITIVE not in MISSING_DATA_STATUSES
    assert STATUS_SOURCE_NOT_AVAILABLE_FOR_EVENT_DATE in MISSING_DATA_STATUSES


def test_all_match_statuses_includes_positive():
    assert STATUS_POSITIVE in ALL_MATCH_STATUSES
    assert MISSING_DATA_STATUSES <= ALL_MATCH_STATUSES