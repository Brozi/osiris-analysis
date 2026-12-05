"""Złóż results/seviri_event_summary.csv z paczki LSA SAF."""

from __future__ import annotations

import csv
from pathlib import Path

from osiris_analysis.config_loader import load_historical_events
from osiris_analysis.seviri.summary import summarize_package, write_summary


def _repo() -> Path:
    return Path(__file__).resolve().parents[3]


def _espi_clocks(path: Path) -> dict[str, str]:
    with path.open(encoding="utf-8") as handle:
        return {row["event_id"]: row["espi_utc"] for row in csv.DictReader(handle)}


def render_report(rows: list[dict[str, str]]) -> str:
    lines = [
        "# Etap 4 — SEVIRI FRP-PIXEL",
        "",
        "Produkt: LSA SAF MSG FRP-PIXEL (LSA-502), HDF5, pełny dysk MSG, slot co 15 minut. "
        "Paczka zweryfikowana (`verify_package.py` PASS). SHA-256 zipa: "
        "`e984bb3499a47b0206fc7cc64840c07f01f73c2569092bd2a9a104b5e4f7639c`. "
        "Surowe pliki są na storage zespołu, nie w git.",
        "",
        "`observation_utc` to początek slotu. Skan nad Polską jest około 10–13 minut później. "
        "Lead time jest pusty, bo w promieniu analizy nie ma potwierdzonego FRP, więc nie ma czego porównać z ESPI.",
        "",
        "Promień to dwa pełne piksele (11,2–13,9 km). Piksel nad Polską ma około 3,4–3,8 × 5,6–6,9 km. "
        "Pożar nie jest przypisywany do jednego aktywa tylko dlatego, że leży w tym pikselu.",
        "",
        "| Zdarzenie | Status najbliższego piksela | Chmura / negatyw / nieprzetworzony (sloty) | Pozytyw w promieniu |",
        "| --- | --- | --- | --- |",
    ]
    for row in rows:
        lines.append(
            f"| `{row['event_id']}` | {row['seviri_status']} | "
            f"{row['n_nearest_cloud']} / {row['n_nearest_negative']} / {row['n_nearest_unprocessed']} | "
            f"{row['n_positive_in_radius']} |"
        )
    lines.extend(
        [
            "",
            "Amica: najbliższy piksel zachmurzony we wszystkich 85 slotach. Status `cloud_obscured`, nie negatyw.",
            "",
            "Baruth i LPP: najbliższy piksel to brzeg wody i nie był przetwarzany (LPP: 94 z 97 slotów; 3 to odblask słońca). Detekcji nie próbowano.",
            "",
            "Stelmet: 72 z 73 slotów. Brak 2020-07-21 20:45Z w archiwum LSA SAF jest `missing_product` dla 24 pikseli tego slotu, nie negatywem. W pozostałych slotach najbliższy piksel był przetwarzany i nie ma FRP.",
            "",
            "Dębica: zero pozytywów. Jeden piksel o 16:30Z, 5,5 km od fabryki, dostał klasę potencjalnego pożaru odrzuconego testem tła. Start pożaru jest 20:00Z. To nie jest detekcja i nie ma lead time.",
            "",
            "Marywilska: najbliższy piksel jest przetwarzany (72 sloty negatyw, 1 chmura). Sześć z 26 pikseli w promieniu ma flagę nieprzetworzonego terenu miejskiego. W promieniu nie ma FRP.",
            "",
            "Anser: najbliższy piksel ma 44 sloty chmur i 29 slotów ważnego negatywu. Status zdarzenia to negatyw, bo część slotów była przetwarzana. Chmurne sloty zostają `cloud_obscured` wiersz po wierszu.",
            "",
            "Pozostałe zdarzenia z ważnym negatywem najbliższego piksela: Tarczyński, Wielton, Agromet. Żadne nie ma potwierdzonego FRP w promieniu.",
            "",
        ]
    )
    extra = [row for row in rows if row["other_assets_in_radius"]]
    if extra:
        lines.append("Inne aktywa z katalogu w promieniu dwóch pikseli, bez przypisania pożaru:")
        lines.append("")
        for row in extra:
            lines.append(f"- `{row['event_id']}`: {row['other_assets_in_radius']}")
        lines.append("")
        lines.append(
            "Lista sąsiadów zostaje listą. Pożar zostaje przy zdarzeniu z katalogu pożarów. "
            "Punkt Boryszew ERG w Sochaczewie (`centroid_to_verify`) leży 1 km od Anser. "
            "Magazyn MODIVO leży 2 km od Stelmet. Druga hala LPP leży 0,2 km od hali z komunikatu."
        )
        lines.append("")
    return "\n".join(lines)


def main(package: Path | None = None) -> None:
    root = _repo()
    package = package or Path("/tmp/seviri_docs/seviri_historical_package")
    events = load_historical_events(root / "config" / "historical_events.yaml")
    rows = summarize_package(
        package,
        [root / "data" / "fire-assets.csv", root / "data" / "public-company-large-assets.csv"],
        _espi_clocks(root / "results" / "text_event_summary.csv"),
        {event.event_id: event.asset_id for event in events},
    )
    order = [event.event_id for event in events]
    rows.sort(key=lambda row: order.index(row["event_id"]))
    write_summary(rows, root / "results" / "seviri_event_summary.csv")
    report = root / "reports" / "historical_multisource_experiment_etap4.md"
    report.write_text(render_report(rows), encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
