from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Iterable

from osiris_analysis.models.event import HistoricalEvent
from osiris_analysis.models.observation import Observation


class SourceAdapter(ABC):
    source_family: str

    @abstractmethod
    def fetch_observations(self, event: HistoricalEvent) -> Iterable[Observation]:
        """Return observations for one event (not implemented in Etap 1)."""
        raise NotImplementedError