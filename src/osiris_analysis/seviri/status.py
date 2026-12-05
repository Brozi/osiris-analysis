"""Status zdarzenia dla SEVIRI FRP-PIXEL.

Pozytyw to tylko potwierdzony pożar (flagi 1 i 2). Chmura, brak pliku,
brzeg wody i piksel nieprzetworzony nie są negatywem. Potencjalny pożar
odrzucony testem tła też nie jest pozytywem.
"""

from __future__ import annotations

STATUS_POSITIVE = "positive"
STATUS_NEGATIVE = "valid_observation_negative"
STATUS_CLOUD = "cloud_obscured"
STATUS_MISSING = "missing_product"


def primary_status(nearest_slot_counts: dict[str, int], n_positive_in_radius: int) -> str:
    if n_positive_in_radius > 0:
        return STATUS_POSITIVE
    counts = dict(nearest_slot_counts)
    counts.pop(STATUS_MISSING, None)
    if not counts:
        return STATUS_MISSING if nearest_slot_counts.get(STATUS_MISSING) else STATUS_NEGATIVE
    negative = counts.get(STATUS_NEGATIVE, 0)
    cloud = counts.get(STATUS_CLOUD, 0)
    unprocessed = {
        key: value
        for key, value in counts.items()
        if key.startswith("not_processed") or key in {"outside_disk", "invalid_input"}
    }
    unprocessed_n = sum(unprocessed.values())
    if unprocessed_n and negative == 0 and unprocessed_n >= cloud:
        return max(unprocessed, key=unprocessed.get)
    if cloud and negative == 0:
        return STATUS_CLOUD
    if negative:
        return STATUS_NEGATIVE
    return max(counts, key=counts.get)


def lead_time_minutes(first_positive_utc: str | None, reference_utc: str | None) -> int | None:
    """Lead time tylko gdy jest potwierdzony piksel FRP i zegar odniesienia."""
    if not first_positive_utc or not reference_utc:
        return None
    from datetime import datetime

    start = datetime.fromisoformat(first_positive_utc.replace("Z", "+00:00"))
    end = datetime.fromisoformat(reference_utc.replace("Z", "+00:00"))
    return int((end - start).total_seconds() // 60)
