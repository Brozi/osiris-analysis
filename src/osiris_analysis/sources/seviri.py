from __future__ import annotations

from pathlib import Path
from typing import Iterable

from osiris_analysis.models.event import HistoricalEvent
from osiris_analysis.models.observation import Observation
from osiris_analysis.sources.base import SourceAdapter


class SeviriAdapter(SourceAdapter):
    """Czyta gotowe observations.csv z paczki LSA SAF. Nie pobiera dysków."""

    source_family = "seviri"

    def __init__(self, package: Path | None = None) -> None:
        self.package = package

    def fetch_observations(self, event: HistoricalEvent) -> Iterable[Observation]:
        if self.package is None:
            return []
        path = self.package / "processed" / event.event_id / "observations.csv"
        if not path.is_file():
            return []
        import csv

        from osiris_analysis.taxonomy import STATUS_POSITIVE

        rows = []
        with path.open(encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                if row["status"] != "positive":
                    continue
                rows.append(
                    Observation(
                        observation_id=f"{event.event_id}-{row['observation_utc']}-{row['pixel_x']}-{row['pixel_y']}",
                        event_id=event.event_id,
                        source_family=self.source_family,
                        source_id="LSA-502",
                        observed_at_utc=row["pixel_acq_time_utc"] or row["observation_utc"],
                        latitude=float(row["pixel_latitude"]) if row["pixel_latitude"] else None,
                        longitude=float(row["pixel_longitude"]) if row["pixel_longitude"] else None,
                        match_status=STATUS_POSITIVE,
                        distance_m=float(row["distance_to_asset_km"]) * 1000 if row["distance_to_asset_km"] else None,
                        confidence=float(row["fire_confidence"]) if row["fire_confidence"] else None,
                        frp_mw=float(row["frp_mw"]) if row["frp_mw"] else None,
                        pixel_size_m=None,
                        entity_link_type=None,
                        entity_link_id=None,
                        raw_ref=row["list_file"] or None,
                        manifest_sha256=None,
                        attributes={"status": row["status"], "satellite": row["satellite"]},
                    )
                )
        return rows