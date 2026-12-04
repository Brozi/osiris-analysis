"""Zestawienie ręcznie sprawdzonych źródeł tekstowych wobec ESPI."""

from __future__ import annotations

import csv
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from osiris_analysis.config_loader import load_historical_events
from osiris_analysis.matching.entity_linking import (
    AGG_NA,
    AGG_NOT_SHOWN,
    ESPI_QUALITIES,
    QUALITY_MINUTE_CONFLICT,
    QUALITY_PUBLICATION_MINUTE,
    TEXT_QUALITIES,
    aggregate_before,
    lead_time_minutes,
    local_date,
    local_instant_to_utc,
    relation_to_espi,
)
from osiris_analysis.models.event import HistoricalEvent

RETRIEVED_UTC = "2026-12-04T21:30:00Z"

OBSERVATION_FIELDS = (
    "observation_id",
    "event_id",
    "tier",
    "publisher",
    "title",
    "url",
    "language",
    "timezone",
    "timestamp_quality",
    "published_local",
    "published_utc",
    "modified_local",
    "modified_utc",
    "alternate_published_local",
    "alternate_published_utc",
    "identifies_event",
    "identifies_asset",
    "identifies_issuer",
    "attribution_basis",
    "notes",
    "retrieved_utc",
)

SUMMARY_FIELDS = (
    "event_id",
    "include_in_espi_benchmark",
    "espi_comparability",
    "first_event_text_utc",
    "first_event_text_quality",
    "first_event_text_source",
    "first_asset_link_utc",
    "first_asset_link_quality",
    "first_asset_link_source",
    "first_issuer_link_utc",
    "first_issuer_link_quality",
    "first_issuer_link_source",
    "espi_utc",
    "espi_utc_alternate",
    "espi_date",
    "espi_quality",
    "text_before_espi",
    "asset_link_before_espi",
    "issuer_link_before_espi",
    "asset_lead_time_minutes",
    "issuer_lead_time_minutes",
    "notes",
)


@dataclass(frozen=True)
class TextObservation:
    observation_id: str
    event_id: str
    tier: str
    publisher: str
    title: str
    url: str
    language: str
    timezone: str
    timestamp_quality: str
    published_local: str
    published_utc: str
    modified_local: str
    modified_utc: str
    alternate_published_local: str
    alternate_published_utc: str
    identifies_event: bool
    identifies_asset: bool
    identifies_issuer: bool
    attribution_basis: str
    notes: str
    retrieved_utc: str

    @property
    def published_date(self) -> str:
        return local_date(self.published_local) or local_date(self.modified_local) or ""

    @property
    def sort_instant(self) -> str:
        return self.published_utc or self.modified_utc


def _repo_root() -> Path:
    cwd = Path.cwd().resolve()
    for candidate in (cwd, *cwd.parents):
        if (candidate / "config" / "historical_events.yaml").is_file():
            return candidate
    return cwd


def curated_path(root: Path | None = None) -> Path:
    return (root or _repo_root()) / "data" / "curated" / "text_sources.yaml"


def _flag(value: Any) -> bool:
    return bool(value)


def _as_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value)


def load_text_observations(path: Path | None = None) -> list[TextObservation]:
    source = path or curated_path()
    with source.open(encoding="utf-8") as fh:
        doc: dict[str, Any] = yaml.safe_load(fh)
    retrieved = _as_text(doc.get("retrieved_utc")) or RETRIEVED_UTC
    rows: list[TextObservation] = []
    for raw in doc["sources"]:
        quality = raw["timestamp_quality"]
        allowed = ESPI_QUALITIES if raw["tier"] == "espi" else TEXT_QUALITIES
        if quality not in allowed:
            raise ValueError(f"{raw['source_id']}: niedozwolona jakość czasu {quality}")
        tz_name = raw["timezone"]
        published_local = _as_text(raw.get("published_local"))
        modified_local = _as_text(raw.get("modified_local"))
        alternate_local = _as_text(raw.get("alternate_published_local"))
        if quality == QUALITY_MINUTE_CONFLICT and not alternate_local:
            raise ValueError(f"{raw['source_id']}: minute_conflict wymaga alternate_published_local")
        rows.append(
            TextObservation(
                observation_id=raw["source_id"],
                event_id=raw["event_id"],
                tier=raw["tier"],
                publisher=raw["publisher"],
                title=raw["title"],
                url=_as_text(raw.get("url")),
                language=raw.get("language") or "",
                timezone=tz_name,
                timestamp_quality=quality,
                published_local=published_local,
                published_utc=local_instant_to_utc(published_local, tz_name) or "",
                modified_local=modified_local,
                modified_utc=local_instant_to_utc(modified_local, tz_name) or "",
                alternate_published_local=alternate_local,
                alternate_published_utc=local_instant_to_utc(alternate_local, tz_name) or "",
                identifies_event=_flag(raw.get("identifies_event")),
                identifies_asset=_flag(raw.get("identifies_asset")),
                identifies_issuer=_flag(raw.get("identifies_issuer")),
                attribution_basis=_as_text(raw.get("attribution_basis")),
                notes=_as_text(raw.get("notes")),
                retrieved_utc=retrieved,
            )
        )
    return rows


def _earliest(rows: list[TextObservation]) -> TextObservation | None:
    if not rows:
        return None

    def key(row: TextObservation) -> tuple[int, str]:
        if row.sort_instant:
            return (0, row.sort_instant)
        if row.published_date:
            return (1, row.published_date)
        return (2, row.observation_id)

    return min(rows, key=key)


def _link_cells(row: TextObservation | None) -> tuple[str, str, str]:
    if row is None:
        return "", "", ""
    return row.sort_instant, row.timestamp_quality, row.observation_id


def _espi_row(rows: list[TextObservation]) -> TextObservation | None:
    found = [row for row in rows if row.tier == "espi"]
    if len(found) > 1:
        raise ValueError(f"Więcej niż jeden rekord ESPI dla {found[0].event_id}")
    return found[0] if found else None


def _comparability(event: HistoricalEvent, espi: TextObservation | None) -> str:
    if not event.include_in_espi_lead_time:
        return "excluded"
    if espi is None:
        return "not_located"
    if espi.timestamp_quality == QUALITY_PUBLICATION_MINUTE:
        return "minute"
    if espi.timestamp_quality == QUALITY_MINUTE_CONFLICT:
        return "minute_conflict"
    return "date_only"


def _relations(rows: list[TextObservation], espi: TextObservation | None, predicate) -> list[str]:
    if espi is None:
        return []
    out: list[str] = []
    for row in rows:
        if row.tier == "espi" or not predicate(row):
            continue
        text_utc = row.sort_instant or None
        out.append(
            relation_to_espi(
                text_quality=row.timestamp_quality,
                text_utc=text_utc,
                text_date=row.published_date or None,
                espi_quality=espi.timestamp_quality,
                espi_utc=espi.published_utc or None,
                espi_utc_alternate=espi.alternate_published_utc or None,
                espi_date=espi.published_date or None,
            )
        )
    return out


def _lead(link: TextObservation | None, espi: TextObservation | None, *, require_flag) -> str:
    if link is None or espi is None or link.tier == "espi" or not require_flag(link):
        return ""
    minutes = lead_time_minutes(
        link.sort_instant or None,
        espi.published_utc or None,
        link.timestamp_quality,
        espi.timestamp_quality,
    )
    return "" if minutes is None else str(minutes)


def summarize_events(
    events: list[HistoricalEvent],
    observations: list[TextObservation],
) -> list[dict[str, str]]:
    by_event: dict[str, list[TextObservation]] = {}
    for row in observations:
        by_event.setdefault(row.event_id, []).append(row)

    summary: list[dict[str, str]] = []
    for event in events:
        rows = by_event.get(event.event_id, [])
        espi = _espi_row(rows)
        comparability = _comparability(event, espi)
        texts = [row for row in rows if row.tier != "espi"]
        asset_rows = [row for row in texts if row.identifies_asset]
        issuer_rows = [row for row in texts if row.identifies_issuer]
        first_text = _earliest(texts)
        first_asset = _earliest(asset_rows)
        first_issuer = _earliest(issuer_rows)
        if comparability in {"excluded", "not_located"}:
            text_before = asset_before = issuer_before = AGG_NA
        else:
            text_before = aggregate_before(_relations(rows, espi, lambda _row: True))
            asset_before = aggregate_before(_relations(rows, espi, lambda row: row.identifies_asset))
            issuer_before = aggregate_before(_relations(rows, espi, lambda row: row.identifies_issuer))
            if not any(row.identifies_asset and row.tier != "espi" for row in rows):
                asset_before = AGG_NOT_SHOWN
            if not any(row.identifies_issuer and row.tier != "espi" for row in rows):
                issuer_before = AGG_NOT_SHOWN
        text_utc, text_q, text_src = _link_cells(first_text)
        asset_utc, asset_q, asset_src = _link_cells(first_asset)
        issuer_utc, issuer_q, issuer_src = _link_cells(first_issuer)
        summary.append(
            {
                "event_id": event.event_id,
                "include_in_espi_benchmark": "true" if event.include_in_espi_lead_time else "false",
                "espi_comparability": comparability,
                "first_event_text_utc": text_utc,
                "first_event_text_quality": text_q,
                "first_event_text_source": text_src,
                "first_asset_link_utc": asset_utc,
                "first_asset_link_quality": asset_q,
                "first_asset_link_source": asset_src,
                "first_issuer_link_utc": issuer_utc,
                "first_issuer_link_quality": issuer_q,
                "first_issuer_link_source": issuer_src,
                "espi_utc": espi.published_utc if espi else "",
                "espi_utc_alternate": espi.alternate_published_utc if espi else "",
                "espi_date": espi.published_date if espi else "",
                "espi_quality": espi.timestamp_quality if espi else "",
                "text_before_espi": text_before,
                "asset_link_before_espi": asset_before,
                "issuer_link_before_espi": issuer_before,
                "asset_lead_time_minutes": _lead(first_asset, espi, require_flag=lambda row: row.identifies_asset),
                "issuer_lead_time_minutes": _lead(
                    first_issuer, espi, require_flag=lambda row: row.identifies_issuer
                ),
                "notes": "",
            }
        )
    return summary


def _write_csv(path: Path, fields: tuple[str, ...], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in fields})


def _median(values: list[int]) -> str:
    if not values:
        return ""
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return str(ordered[mid])
    return str((ordered[mid - 1] + ordered[mid]) / 2)


def _count(rows: list[dict[str, str]], field: str, *values: str) -> int:
    return sum(1 for row in rows if row[field] in values)


def render_report(summary: list[dict[str, str]], observation_count: int) -> str:
    benchmark = [row for row in summary if row["include_in_espi_benchmark"] == "true"]
    comparable = [row for row in benchmark if row["espi_comparability"] in {"minute", "minute_conflict", "date_only"}]
    issuer_leads = [int(row["issuer_lead_time_minutes"]) for row in benchmark if row["issuer_lead_time_minutes"]]
    asset_leads = [int(row["asset_lead_time_minutes"]) for row in benchmark if row["asset_lead_time_minutes"]]

    def line(row: dict[str, str]) -> str:
        return (
            f"| `{row['event_id']}` | {row['espi_comparability']} | {row['text_before_espi']} "
            f"| {row['asset_link_before_espi']} | {row['issuer_link_before_espi']} "
            f"| {row['asset_lead_time_minutes'] or '—'} | {row['issuer_lead_time_minutes'] or '—'} |"
        )

    body = "\n".join(line(row) for row in summary)
    return f"""# Etap 2 — tekst lokalny i ESPI

Zakres: te same 10 zdarzeń. Bez pobierania SEVIRI, FCI, SLSTR i GIOŚ.
Źródła są ręcznie sprawdzonymi cytowaniami (URL, wydawca, znacznik czasu, skrót faktu).
Pełnych HTML nie archiwizowano. Czas kwerendy: {RETRIEVED_UTC}. Rekordów tekstowych: {observation_count}.

## Reguły

- `publication_minute` — na stronie widać datę i godzinę publikacji. Tylko taka para (tekst i ESPI) dostaje lead time w minutach.
- `last_modified` — widać czas aktualizacji, nie pierwotnej publikacji. Jeżeli ta aktualizacja jest wcześniejsza niż ESPI, werdykt to `yes_upper_bound` (tekst istniał najpóźniej wtedy). Lead time zostaje pusty.
- `date_only` / `date_inferred` — sama data. Werdykt „wcześniej” jest możliwy tylko wobec innego dnia kalendarzowego. Tego samego dnia wynik to `unknown`.
- `minute_conflict` — dwa zegary publikacji ESPI się różnią. Lead time pusty. „Wcześniej” tylko wtedy, gdy tekst jest przed oboma zegarami.
- Link do aktywa nie jest linkiem do emitenta. Hala w CTPark bez nazwy LPP oraz Agromet ZEHS bez nazwy Hydrotor zostają przy aktywie.
- Anser nie wchodzi do licznika ESPI (`excluded`).
- Czas alarmu PSP cytowany w artykule jest czasem zdarzenia, nie czasem publikacji komunikatu PSP. `first_official_psp_utc` zostaje puste, jeśli nie ma osobnej publikacji PSP z godziną.

## Liczniki

Benchmark ESPI: {len(benchmark)} zdarzeń (Anser wyłączony).
Porównywalne ESPI (minuta, konflikt minut albo data bez godziny): {len(comparable)}.
Bez odnalezionego ESPI: { _count(benchmark, "espi_comparability", "not_located") }.

Wśród porównywalnych:

- tekst przed ESPI (`yes` lub `yes_upper_bound`): {_count(comparable, "text_before_espi", "yes", "yes_upper_bound")}
- link do aktywa przed ESPI: {_count(comparable, "asset_link_before_espi", "yes", "yes_upper_bound")}
- link do emitenta przed ESPI (`yes` lub `yes_upper_bound`): {_count(comparable, "issuer_link_before_espi", "yes", "yes_upper_bound")}
- brak rozstrzygnięcia (`unknown`): tekst {_count(comparable, "text_before_espi", "unknown")}, aktywo {_count(comparable, "asset_link_before_espi", "unknown")}, emitent {_count(comparable, "issuer_link_before_espi", "unknown")}

Lead time w minutach, tylko `publication_minute` wobec `publication_minute`:

- aktywo: {", ".join(str(v) for v in asset_leads) or "brak"}; mediana {_median(asset_leads) or "—"}; n={len(asset_leads)}
- emitent: {", ".join(str(v) for v in issuer_leads) or "brak"}; mediana {_median(issuer_leads) or "—"}; n={len(issuer_leads)}

## Tabela

| Zdarzenie | ESPI | Tekst wcześniej | Aktywo wcześniej | Emitent wcześniej | Lead aktywa (min) | Lead emitenta (min) |
| --- | --- | --- | --- | --- | --- | --- |
{body}

`not_applicable` — brak porównywalnego ESPI albo zdarzenie wyłączone z benchmarku.
`not_shown` — w sprawdzonym zestawie nie ma wcześniejszego linku tego typu.
`unknown` — znacznik czasu nie pozwala rozstrzygnąć (najczęściej ta sama data bez godziny).
`yes_upper_bound` — rozstrzyga czas modyfikacji, nie pierwotna publikacja.

## Czego ten etap nie robi

Nie pobiera archiwów satelitarnych ani GIOŚ. Nie traktuje braku rekordu w tym zestawie jako dowodu, że żaden tekst nie istniał. Nie nadpisuje pustego `event_start_utc` dla Amiki i LPP, bo cytowane materiały nie podają godziny początku ognia.
"""


def observation_dicts(rows: list[TextObservation]) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    for row in rows:
        out.append({field: _as_text(getattr(row, field)) for field in OBSERVATION_FIELDS})
        out[-1]["identifies_event"] = "true" if row.identifies_event else "false"
        out[-1]["identifies_asset"] = "true" if row.identifies_asset else "false"
        out[-1]["identifies_issuer"] = "true" if row.identifies_issuer else "false"
    return out


def write_text_outputs(root: Path | None = None) -> dict[str, Path]:
    base = root or _repo_root()
    observations = load_text_observations(curated_path(base))
    events = load_historical_events(base / "config" / "historical_events.yaml")
    summary = summarize_events(events, observations)
    obs_path = base / "results" / "text_observations.csv"
    sum_path = base / "results" / "text_event_summary.csv"
    report_path = base / "reports" / "historical_multisource_experiment_etap2.md"
    manifest_path = base / "data" / "manifests" / "text_stage2.json"
    _write_csv(obs_path, OBSERVATION_FIELDS, observation_dicts(observations))
    _write_csv(sum_path, SUMMARY_FIELDS, summary)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(render_report(summary, len(observations)), encoding="utf-8")
    payload = {
        "stage": 2,
        "retrieved_utc": RETRIEVED_UTC,
        "note": "Pełnych HTML nie archiwizowano. Manifest obejmuje kuratorski YAML i małe CSV wyników.",
        "files": [
            _file_record(base / "data" / "curated" / "text_sources.yaml"),
            _file_record(obs_path),
            _file_record(sum_path),
        ],
    }
    manifest_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {"observations": obs_path, "summary": sum_path, "report": report_path, "manifest": manifest_path}


def _file_record(path: Path) -> dict[str, Any]:
    data = path.read_bytes()
    return {"path": path.name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def main() -> None:
    written = write_text_outputs()
    for key, path in written.items():
        print(f"{key}: {path}")


if __name__ == "__main__":
    main()
