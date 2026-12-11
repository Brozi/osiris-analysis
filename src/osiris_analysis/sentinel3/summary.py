"""Macierz obserwowalności SLSTR z przetworzonych tabel paczki."""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import yaml

from osiris_analysis.sentinel3.status import (
    Overpass,
    ThermalSample,
    classify_observability,
    parse_utc,
)

MATRIX_FIELDS = (
    "event_id",
    "window_basis",
    "fire_window_start_utc",
    "fire_window_end_utc",
    "extended_window_end_utc",
    "observable_during_fire",
    "detected_during_fire",
    "post_fire_observation",
    "post_fire_thermal_candidate",
    "primary_status",
    "official_frp_detection",
    "positive_frp_observations",
    "nearest_frp_distance_km",
    "lead_time_minutes",
    "frp_products_found",
    "frp_products_downloaded",
    "frp_valid_observations",
    "l1b_products_found",
    "l1b_products_downloaded",
    "l1b_valid_observations",
)

TIMELINE_FIELDS = (
    "event_id",
    "utc",
    "role",
    "relation",
    "detail",
)


def load_clocks(events_yaml: Path) -> dict[str, dict[str, datetime | None]]:
    document = yaml.safe_load(events_yaml.read_text(encoding="utf-8"))
    clocks = {}
    for raw in document["events"]:
        clocks[raw["event_id"]] = {
            "start": parse_utc(raw.get("event_start_utc")),
            "end": parse_utc(raw.get("event_end_utc")),
            "active_flame_end": parse_utc(raw.get("active_flame_end_utc")),
        }
    return clocks


def build_matrix(package: Path, clocks: dict[str, dict[str, datetime | None]]) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    status_rows = _read_csv(package / "event_status.csv")
    catalog = _read_csv(package / "catalog_granules_all.csv")
    by_event_catalog: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in catalog:
        by_event_catalog[row["event_id"]].append(row)
    period = {row["event_id"]: row.get("slstr_period_available", "") for row in status_rows}
    order = [event_id for event_id in clocks if event_id in period]
    matrix = []
    timeline = []
    for event_id in order:
        clock = clocks[event_id]
        processed = package / "processed" / event_id
        granules = _read_csv(processed / "granules.csv")
        valid_rows = _read_csv(processed / "valid_observations.csv")
        thermal_rows = _read_csv(processed / "thermal_anomaly.csv")
        frp_rows = _read_csv(processed / "frp_observations.csv")
        catalog_rows = by_event_catalog.get(event_id, [])
        overpasses = [_overpass(row) for row in granules if row.get("sensing_start_utc")]
        samples = [_thermal(row) for row in thermal_rows]
        distances = [_float(row.get("distance_to_asset_km")) for row in frp_rows]
        result = classify_observability(
            event_start=clock["start"],
            event_end=clock["end"],
            active_flame_end=clock["active_flame_end"],
            frp_product_available=_frp_available(period.get(event_id, ""), catalog_rows),
            overpasses=overpasses,
            thermal_samples=samples,
            positive_frp_observations=len(frp_rows),
            frp_distances_km=distances,
        )
        matrix.append(
            _matrix_row(
                event_id,
                result,
                len(frp_rows),
                _product_counts(catalog_rows, granules, valid_rows, thermal_rows),
            )
        )
        timeline.extend(_timeline_rows(event_id, result.window, granules, thermal_rows))
    return matrix, timeline


def metrics(rows: list[dict[str, str]]) -> dict:
    events = len(rows)
    detected = sum(row["detected_during_fire"] == "true" for row in rows)
    observable = sum(row["observable_during_fire"] == "true" for row in rows)
    return {
        "n_events": events,
        "operational_recall": _ratio(detected, events),
        "conditional_recall": _ratio(detected, observable),
        "observability_rate": _ratio(observable, events),
    }


def render_report(rows: list[dict[str, str]], timeline: list[dict[str, str]], scores: dict) -> str:
    lines = [
        "# Sentinel-3 SLSTR — obserwowalność",
        "",
        "Produkt oficjalny to SLSTR Level-2 FRP (NTC). Analiza termiczna L1B jest osobna i nie wchodzi do statusu FRP. "
        "Okno pożaru jest rzeczywiste, gdy w katalogu jest `event_end_utc` albo `active_flame_end_utc`. "
        "W tych dziesięciu zdarzeniach końca nie ma, więc okno główne to start + 4 h, a rozszerzone start + 12 h. "
        "Przelot z okna rozszerzonego nie zmienia braku przelotu w oknie głównym.",
        "",
        "Próg kandydata termicznego jest ten sam co w etapie powietrza: robust z ≥ 4 na czystym pikselu S7 albo S7−S8 "
        "po końcu okna głównego. Jedna scena, bez wymogu dwóch godzin.",
        "",
        "## Oficjalny produkt FRP",
        "",
        "Żaden plik `frp_observations.csv` nie ma piksela FRP. `nearest_frp_distance_km` jest puste, nie 0. "
        "Archiwum FRP NTC zaczyna się 2020-08-08, a NRT EUMETSAT 2021-01-01. Amica, Pfleiderer i Stelmet mają "
        "`source_not_available_for_event_date`. To nie jest false negative.",
        "",
        "| Zdarzenie | Status | FRP | Odległość |",
        "| --- | --- | --- | --- |",
    ]
    for row in rows:
        distance = row["nearest_frp_distance_km"] or "puste"
        lines.append(
            f"| `{row['event_id']}` | {row['primary_status']} | {row['official_frp_detection']} | {distance} |"
        )
    lines.extend(
        [
            "",
            "## Obserwowalność w oknie pożaru",
            "",
            "| Zdarzenie | Okno | Observable | Detected |",
            "| --- | --- | --- | --- |",
        ]
    )
    for row in rows:
        lines.append(
            f"| `{row['event_id']}` | {row['window_basis']} | {row['observable_during_fire']} | {row['detected_during_fire']} |"
        )
    lines.extend(
        [
            "",
            "Marywilska: w 2024-05-12 01:30–05:30Z nie ma przelotu nad aktywem. "
            "`observable_during_fire` = false, `detected_during_fire` = not_evaluable, "
            "`primary_status` = no_overpass_during_fire.",
            "",
            "## Analiza termiczna",
            "",
            "Kandydat termiczny dotyczy scen po oknie głównym, z czystym pikselem i robust z ≥ 4. "
            "Piksel pod chmurą oraz scena sprzed startu zostają poza tą klasą. "
            "Brak siatki albo nieznany start daje not_evaluable.",
            "",
            "| Zdarzenie | Kandydat po oknie |",
            "| --- | --- |",
        ]
    )
    for row in rows:
        lines.append(f"| `{row['event_id']}` | {row['post_fire_thermal_candidate']} |")
    lines.extend(
        [
            "",
            "## Po oknie głównym",
            "",
            "Poniższe obserwacje są późniejsze niż start + 4 h i wcześniejsze niż start + 12 h. "
            "Status okna pożaru zostaje taki, jaki wyszedł z przelotów wewnątrz tych czterech godzin.",
            "",
            "| Zdarzenie | Obserwacja po oknie |",
            "| --- | --- |",
        ]
    )
    for row in rows:
        lines.append(f"| `{row['event_id']}` | {row['post_fire_observation']} |")
    op = scores["operational_recall"]
    cond = scores["conditional_recall"]
    obs = scores["observability_rate"]
    lines.extend(
        [
            "",
            "## Metryki",
            "",
            f"- operational_recall = {op['numerator']}/{op['denominator']} (detekcje / wszystkie zdarzenia).",
            f"- conditional_recall = {cond['numerator']}/{cond['denominator']} (detekcje / zdarzenia obserwowalne).",
            f"- observability_rate = {obs['numerator']}/{obs['denominator']} (obserwowalne / wszystkie zdarzenia).",
            "",
            "Jedynym zdarzeniem z ważną obserwacją w oknie pożaru jest Agromet. Stąd mianownik conditional_recall wynosi 1.",
            "",
            "## Osie czasu",
            "",
        ]
    )
    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    for item in timeline:
        grouped[item["event_id"]].append(item)
    for row in rows:
        lines.append(f"### `{row['event_id']}`")
        lines.append("")
        lines.append("| Czas UTC | Rola | Położenie |")
        lines.append("| --- | --- | --- |")
        for item in grouped[row["event_id"]]:
            lines.append(f"| {item['utc']} | {item['role']} | {item['relation']} |")
        lines.append("")
    return "\n".join(lines)


def _matrix_row(event_id: str, result, positive_count: int, counts: dict[str, int]) -> dict[str, str]:
    window = result.window
    return {
        "event_id": event_id,
        "window_basis": window.basis,
        "fire_window_start_utc": _iso(window.start),
        "fire_window_end_utc": _iso(window.fire_end),
        "extended_window_end_utc": _iso(window.extended_end),
        "observable_during_fire": result.observable_during_fire,
        "detected_during_fire": result.detected_during_fire,
        "post_fire_observation": "true" if result.post_fire_observation else "false",
        "post_fire_thermal_candidate": result.post_fire_thermal_candidate,
        "primary_status": result.primary_status,
        "official_frp_detection": "true" if result.official_frp_detection else "false",
        "positive_frp_observations": str(positive_count),
        "nearest_frp_distance_km": "" if result.nearest_frp_distance_km is None else f"{result.nearest_frp_distance_km:.3f}",
        "lead_time_minutes": "" if result.lead_time_minutes is None else str(result.lead_time_minutes),
        "frp_products_found": str(counts["frp_found"]),
        "frp_products_downloaded": str(counts["frp_downloaded"]),
        "frp_valid_observations": str(counts["frp_valid"]),
        "l1b_products_found": str(counts["l1b_found"]),
        "l1b_products_downloaded": str(counts["l1b_downloaded"]),
        "l1b_valid_observations": str(counts["l1b_valid"]),
    }


def _timeline_rows(event_id: str, window, granules: list[dict[str, str]], thermal_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    rows = []
    if window.start is not None:
        rows.append(_mark(event_id, window.start, "fire_start", "start"))
        rows.append(_mark(event_id, window.fire_end, "fire_window_end", window.basis))
        rows.append(_mark(event_id, window.extended_end, "extended_window_end", "extended"))
    for granule in granules:
        moment = parse_utc(granule.get("asset_observation_utc")) or parse_utc(granule.get("sensing_start_utc"))
        if moment is None:
            continue
        rows.append(
            {
                "event_id": event_id,
                "utc": _iso(moment),
                "role": "frp_overpass",
                "relation": _relation(moment, window),
                "detail": granule.get("observation_status", ""),
            }
        )
    seen = set()
    for sample in thermal_rows:
        moment = parse_utc(sample.get("observation_utc"))
        product = sample.get("product_id", "")
        if moment is None or product in seen or sample.get("quantity") != "S7_BT_3.74um":
            continue
        if "asset_not_on_measured_grid" in sample.get("notes", ""):
            continue
        seen.add(product)
        rows.append(
            {
                "event_id": event_id,
                "utc": _iso(moment),
                "role": "thermal_s7",
                "relation": _relation(moment, window),
                "detail": sample.get("asset_cloud_summary", ""),
            }
        )
    rows.sort(key=lambda item: item["utc"])
    return rows


def _mark(event_id: str, moment: datetime | None, role: str, relation: str) -> dict[str, str]:
    return {
        "event_id": event_id,
        "utc": _iso(moment),
        "role": role,
        "relation": relation,
        "detail": "",
    }


def _relation(moment: datetime, window) -> str:
    if window.start is None or window.fire_end is None:
        return "time_unknown"
    if moment < window.start:
        return "before_fire"
    if moment <= window.fire_end:
        return "during_fire"
    if window.extended_end is not None and moment <= window.extended_end:
        return "post_fire"
    return "outside_extended"


def _product_counts(catalog_rows, granules, valid_rows, thermal_rows) -> dict[str, int]:
    frp_catalog = [row for row in catalog_rows if "FRP" in row.get("product_type", "")]
    l1b_catalog = [row for row in catalog_rows if "RBT" in row.get("product_type", "")]
    l1b_products = {row.get("product_id", "") for row in thermal_rows if row.get("product_id")}
    l1b_valid = {
        row.get("product_id", "")
        for row in thermal_rows
        if row.get("product_id") and row.get("value_physical") and "asset_not_on_measured_grid" not in row.get("notes", "")
    }
    return {
        "frp_found": len(frp_catalog),
        "frp_downloaded": len({row.get("product_id", "") for row in granules if row.get("product_id")}),
        "frp_valid": sum(1 for row in valid_rows if row.get("valid_observation") == "True"),
        "l1b_found": len(l1b_catalog),
        "l1b_downloaded": len(l1b_products),
        "l1b_valid": len(l1b_valid),
    }


def _frp_available(period: str, catalog_rows: list[dict[str, str]]) -> bool:
    if "FRP_NTC=no" in period and "FRP_NRT_EUMETSAT=no" in period:
        return False
    return any("FRP" in row.get("product_type", "") for row in catalog_rows)


def _overpass(row: dict[str, str]) -> Overpass:
    start = parse_utc(row.get("sensing_start_utc"))
    end = parse_utc(row.get("sensing_end_utc")) or start
    return Overpass(
        sensing_start=start,
        sensing_end=end,
        asset_time=parse_utc(row.get("asset_observation_utc")),
        inside_footprint=row.get("asset_inside_footprint") == "True",
        status=row.get("observation_status", ""),
        valid=row.get("valid_spatial_observation") == "True",
        frp_pixels=_int(row.get("frp_pixels_within_25km")),
    )


def _thermal(row: dict[str, str]) -> ThermalSample:
    notes = row.get("notes", "")
    value = row.get("value_physical", "")
    return ThermalSample(
        observed_at=parse_utc(row.get("observation_utc")),
        robust_z=_float(row.get("robust_z")),
        quantity=row.get("quantity", ""),
        cloud=row.get("asset_cloud_summary", ""),
        on_grid=bool(value) and "asset_not_on_measured_grid" not in notes,
    )


def _ratio(numerator: int, denominator: int) -> dict[str, int | None]:
    return {
        "numerator": numerator,
        "denominator": denominator,
        "value": None if denominator == 0 else numerator / denominator,
    }


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    with path.open(encoding="utf-8", newline="") as handle:
        return [row for row in csv.DictReader(handle) if any(row.values())]


def _iso(moment: datetime | None) -> str:
    if moment is None:
        return ""
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def _float(value: str | None) -> float | None:
    if value is None or str(value).strip() == "":
        return None
    return float(value)


def _int(value: str | None) -> int:
    if value is None or str(value).strip() == "":
        return 0
    return int(float(value))


def write_csv(path: Path, fields: tuple[str, ...], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
