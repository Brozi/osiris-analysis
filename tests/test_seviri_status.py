from osiris_analysis.seviri.status import lead_time_minutes, primary_status


def test_missing_slot_is_not_a_negative():
    assert primary_status({"missing_product": 1}, 0) == "missing_product"
    assert (
        primary_status({"valid_observation_negative": 58, "cloud_obscured": 14, "missing_product": 1}, 0)
        == "valid_observation_negative"
    )


def test_cloud_and_water_edge_are_not_negatives():
    assert primary_status({"cloud_obscured": 85}, 0) == "cloud_obscured"
    assert primary_status({"not_processed_water_edge": 72}, 0) == "not_processed_water_edge"
    assert (
        primary_status({"not_processed_water_edge": 94, "not_processed_sunglint": 3}, 0)
        == "not_processed_water_edge"
    )


def test_potential_fire_is_not_a_positive_and_has_no_lead_time():
    assert (
        primary_status({"valid_observation_negative": 73, "potential_fire_rejected_background_test": 1}, 0)
        == "valid_observation_negative"
    )
    assert primary_status({"valid_observation_negative": 10}, 2) == "positive"
    assert lead_time_minutes(None, "2024-05-12T19:59:00Z") is None
    assert lead_time_minutes("2024-05-12T02:00:00Z", "2024-05-12T19:59:00Z") == 1079
