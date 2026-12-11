"""Zapisz macierz SLSTR, metryki, raport i oś czasu."""

from __future__ import annotations

from pathlib import Path

from osiris_analysis.sentinel3.summary import (
    MATRIX_FIELDS,
    TIMELINE_FIELDS,
    build_matrix,
    load_clocks,
    metrics,
    render_report,
    write_csv,
    write_json,
)


def _repo() -> Path:
    return Path(__file__).resolve().parents[3]


def main() -> None:
    root = _repo()
    package = root / "data" / "sentinel3"
    rows, timeline = build_matrix(package, load_clocks(root / "config" / "historical_events.yaml"))
    scores = metrics(rows)
    write_csv(root / "results" / "sentinel3_event_matrix.csv", MATRIX_FIELDS, rows)
    write_csv(root / "results" / "sentinel3_timeline.csv", TIMELINE_FIELDS, timeline)
    write_json(root / "results" / "sentinel3_metrics.json", scores)
    report = root / "reports" / "sentinel3_observability.md"
    report.write_text(render_report(rows, timeline, scores), encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
