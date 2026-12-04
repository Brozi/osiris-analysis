from __future__ import annotations

from typing import Iterable

from osiris_analysis.models.event import HistoricalEvent
from osiris_analysis.models.observation import Observation
from osiris_analysis.sources.base import SourceAdapter


class EeaAirQualityAdapter(SourceAdapter):
    source_family = "eea_air_quality"

    def fetch_observations(self, event: HistoricalEvent) -> Iterable[Observation]:
        return []