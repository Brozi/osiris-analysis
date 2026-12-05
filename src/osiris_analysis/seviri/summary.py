"""Zestawienie paczki LSA SAF FRP-PIXEL do jednego statusu na zdarzenie."""

from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from osiris_analysis.matching.spatial import haversine_m
from osiris_analysis.seviri.status import lead_time_minutes, primary_status

FIELDS = (
    "event_id",
    "satellite",
    "radius_km",
    "pixel_km",
    "slots_expected",
    "slots_missing",
    "nearest_distance_km",
    "seviri_status",
    "n_nearest_negative",
    "n_nearest_cloud",
    "n_nearest_unprocessed",
    "n_positive_in_radius",
    "n_potential_fire_in_radius",
    "potential_fire_note",
    "other_assets_in_radius",
    "lead_time_vs_espi_minutes",
    "notes",
)


def summarize_package(
    package: Path,
    asset_csvs: list[Path],
    espi_utc_by_event: dict[str, str],
    asset_id_by_event: dict[str, str],
) -> list[dict[str, str]]:
    assets = _load_assets(asset_csvs)
    rows = []
    processed = package / "processed"
    for event_dir in sorted(path for path in processed.iterdir() if path.is_dir()):
        meta = json.loads((event_dir / "metadata.json").read_text(encoding="utf-8"))
        observations = list(csv.DictReader((event_dir / "observations.csv").open(encoding="utf-8")))
        rows.append(
            _summarize_event(
                meta,
                observations,
                assets,
                espi_utc_by_event.get(event_dir.name, ""),
                asset_id_by_event.get(event_dir.name, ""),
            )
        )
    return rows


def _summarize_event(
    meta: dict,
    observations: list[dict[str, str]],
    assets: list[dict],
    espi_utc: str,
    own_asset_id: str,
) -> dict[str, str]:
    event = meta["event"]
    by_slot: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in observations:
        by_slot[row["observation_utc"]].append(row)
    nearest_counts: Counter[str] = Counter()
    nearest_distance = None
    for items in by_slot.values():
        if items and all(item["status"] == "missing_product" for item in items):
            nearest_counts["missing_product"] += 1
            continue
        usable = [item for item in items if item["distance_to_asset_km"]]
        if not usable:
            continue
        nearest = min(usable, key=lambda item: float(item["distance_to_asset_km"]))
        nearest_counts[nearest["status"]] += 1
        nearest_distance = float(nearest["distance_to_asset_km"])
    n_positive = sum(1 for row in observations if row["status"] == "positive")
    potential = [row for row in observations if row["status"].startswith("potential_fire")]
    status = primary_status(nearest_counts, n_positive)
    others = _assets_in_radius(
        event["latitude"],
        event["longitude"],
        float(meta["radius_km"]) * 1000,
        own_asset_id,
        assets,
    )
    note = _note(status, int(meta["slots_missing"]), potential)
    return {
        "event_id": event["event_id"],
        "satellite": ",".join(meta.get("satellites_in_files") or []),
        "radius_km": f"{meta['radius_km']:.3f}",
        "pixel_km": f"{meta['pixel_dx_km_at_asset']:.2f} x {meta['pixel_dy_km_at_asset']:.2f}",
        "slots_expected": str(meta["slots_expected"]),
        "slots_missing": str(meta["slots_missing"]),
        "nearest_distance_km": "" if nearest_distance is None else f"{nearest_distance:.2f}",
        "seviri_status": status,
        "n_nearest_negative": str(nearest_counts.get("valid_observation_negative", 0)),
        "n_nearest_cloud": str(nearest_counts.get("cloud_obscured", 0)),
        "n_nearest_unprocessed": str(
            sum(value for key, value in nearest_counts.items() if key.startswith("not_processed"))
        ),
        "n_positive_in_radius": str(n_positive),
        "n_potential_fire_in_radius": str(len(potential)),
        "potential_fire_note": _potential_note(potential),
        "other_assets_in_radius": ";".join(others),
        "lead_time_vs_espi_minutes": "" if n_positive == 0 or not espi_utc else "",
        "notes": note,
    }


def _potential_note(rows: list[dict[str, str]]) -> str:
    if not rows:
        return ""
    parts = []
    for row in rows:
        parts.append(
            f"{row['observation_utc']} {row['status']} {row['distance_to_asset_km']} km"
        )
    return "; ".join(parts)


def _note(status: str, slots_missing: int, potential: list[dict[str, str]]) -> str:
    bits = []
    if status == "missing_product":
        bits.append("Brak pliku w archiwum nie jest negatywem.")
    elif status == "cloud_obscured":
        bits.append("Najbliższy piksel zachmurzony. Detekcji nie próbowano. To nie jest negatyw.")
    elif status.startswith("not_processed"):
        bits.append("Najbliższy piksel nie był przetwarzany. Detekcji nie próbowano. To nie jest negatyw.")
    elif status == "valid_observation_negative":
        bits.append("Najbliższy piksel był przetwarzany i nie ma potwierdzonego FRP.")
    if slots_missing:
        bits.append(f"Brakujących slotów: {slots_missing}. Zapisane jako missing_product, nie jako negatyw.")
    if potential:
        bits.append("Piksel odrzucony testem tła nie jest pozytywem i nie dostaje lead time.")
    if status != "positive":
        bits.append("Lead time wobec ESPI pusty: brak potwierdzonego FRP.")
    return " ".join(bits)


def _assets_in_radius(
    latitude: float,
    longitude: float,
    radius_m: float,
    own_asset_id: str,
    assets: list[dict],
) -> list[str]:
    found = []
    for asset in assets:
        if asset["asset_id"] == own_asset_id:
            continue
        distance = haversine_m(latitude, longitude, asset["latitude"], asset["longitude"])
        if distance <= radius_m:
            found.append(f"{asset['asset_id']}:{distance / 1000:.1f}km")
    return found


def _load_assets(paths: list[Path]) -> list[dict]:
    found = []
    seen = set()
    for path in paths:
        with path.open(encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                if not row.get("latitude") or not row.get("longitude"):
                    continue
                asset_id = row["asset_id"]
                if asset_id in seen:
                    continue
                seen.add(asset_id)
                found.append(
                    {
                        "asset_id": asset_id,
                        "latitude": float(row["latitude"]),
                        "longitude": float(row["longitude"]),
                    }
                )
    return found


def write_summary(rows: list[dict[str, str]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
