from __future__ import annotations

from typing import Iterable

from osiris_analysis.models.event import HistoricalEvent
from osiris_analysis.models.observation import Observation
from osiris_analysis.sources.base import SourceAdapter


class Sentinel3SlstrAdapter(SourceAdapter):
    """Czyta przetworzoną macierz SLSTR. Nie pobiera granulek."""

    source_family = "sentinel3_slstr"

    def fetch_observations(self, event: HistoricalEvent) -> Iterable[Observation]:
        return []