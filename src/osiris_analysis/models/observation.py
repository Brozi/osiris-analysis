from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional


@dataclass(frozen=True, slots=True)
class Observation:
    """
    Pojedyncza obserwacja z dowolnej rodziny źródła, zlinkowana do zdarzenia.

    Pola czasowe i przestrzenne jako ISO-8601 UTC string / WGS84 (lat, lon).
    """

    observation_id: str
    event_id: str
    source_family: str
    source_id: Optional[str]
    observed_at_utc: str
    latitude: Optional[float]
    longitude: Optional[float]
    match_status: str
    distance_m: Optional[float]
    confidence: Optional[float]
    frp_mw: Optional[float]
    pixel_size_m: Optional[float]
    entity_link_type: Optional[str]
    entity_link_id: Optional[str]
    raw_ref: Optional[str]
    manifest_sha256: Optional[str]
    attributes: Optional[dict[str, Any]] = None