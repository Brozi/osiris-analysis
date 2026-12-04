from __future__ import annotations

from pathlib import Path
from typing import Iterable

from osiris_analysis.models.event import HistoricalEvent
from osiris_analysis.models.observation import Observation
from osiris_analysis.sources.base import SourceAdapter
DEFAULT_FIRMS_PATH = Path("data/all-firms.csv")


class FirmsReferenceAdapter(SourceAdapter):
    """
    Reference adapter for existing FIRMS pipeline output.

    Etap 1: no reimplementation of cross-reference.py; points at all-firms.csv only.
    """

    source_family = "firms"

    def __init__(self, firms_path: Path | None = None) -> None:
        self.firms_path = firms_path or DEFAULT_FIRMS_PATH

    def fetch_observations(self, event: HistoricalEvent) -> Iterable[Observation]:
        return []