"""Kuratorskie źródła tekstowe (PSP w cytacie prasowym, media lokalne, ESPI)."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

from osiris_analysis.analysis.text_summary import TextObservation, load_text_observations
from osiris_analysis.matching.entity_linking import LINK_ESPI, strongest_link
from osiris_analysis.models.event import HistoricalEvent
from osiris_analysis.models.observation import Observation
from osiris_analysis.sources.base import SourceAdapter
from osiris_analysis.taxonomy import STATUS_POSITIVE


class TextLocalAdapter(SourceAdapter):
    source_family = "text_local"

    def __init__(self, curated_path: Path | None = None) -> None:
        self.curated_path = curated_path

    def fetch_observations(self, event: HistoricalEvent) -> Iterable[Observation]:
        rows = load_text_observations(self.curated_path)
        for row in rows:
            if row.event_id == event.event_id:
                yield _to_observation(row)


def _to_observation(row: TextObservation) -> Observation:
    link = LINK_ESPI if row.tier == "espi" else strongest_link(
        row.identifies_issuer, row.identifies_asset, row.identifies_event
    )
    return Observation(
        observation_id=row.observation_id,
        event_id=row.event_id,
        source_family="text_local",
        source_id=row.observation_id,
        observed_at_utc=row.sort_instant,
        latitude=None,
        longitude=None,
        match_status=STATUS_POSITIVE,
        distance_m=None,
        confidence=None,
        frp_mw=None,
        pixel_size_m=None,
        entity_link_type=link,
        entity_link_id=row.event_id,
        raw_ref=row.url or None,
        manifest_sha256=None,
        attributes={
            "timestamp_quality": row.timestamp_quality,
            "identifies_event": row.identifies_event,
            "identifies_asset": row.identifies_asset,
            "identifies_issuer": row.identifies_issuer,
            "publisher": row.publisher,
            "tier": row.tier,
        },
    )
