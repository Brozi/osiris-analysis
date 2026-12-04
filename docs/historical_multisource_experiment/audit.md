# Audyt repozytorium — eksperyment wieloźródłowy (Etap 1)

Data audytu: 2026-12-04  
HEAD repozytorium w momencie startu: `63014f7` (`feat(data): add viirs-all dataset`)  
Gałąź robocza: `BZ` (commity eksperymentu retrospektywnego; `main` bez zmian w tym etapie).

## 1. Struktura repozytorium (stan wyjściowy)

```
.
├── clean-fire.py              # merge zdarzeń z aktywami, okna wyszukiwania FIRMS
├── clean-firms.py             # sklejenie MODIS/SNPP/VIIRS → all-firms.csv
├── cross-reference.py         # dopasowanie 10 zdarzeń do FIRMS (wynik na stdout)
├── README.md                  # krótki opis plików CSV
├── requirements.txt           # numpy, pandas (brak pytest)
├── data/
│   ├── fire-events.csv        # 10 zdarzeń (źródło prawdy zdarzeń)
│   ├── fire-assets.csv        # aktywa powiązane ze zdarzeniami (+ 2 dodatkowe LPP ecom)
│   ├── fire-events-assets.csv # wynik clean-fire.py
│   ├── all-firms.csv          # master FIRMS (~558k wierszy)
│   ├── fires-all.csv          # starszy zbiór (nieużywany w cross-reference)
│   ├── modis-*, snpp-*, viirs-*  # surowe i zlepione satelity
│   └── public-company-large-assets.csv
└── (brak tests/, src/, config/, docs/, results/, reports/)
```

Brak: testów jednostkowych, manifestów pochodzenia, pipeline CI, skryptów klastrowych (Ares/Athena/LLMLAB), zunifikowanego modelu obserwacji.

## 2. Eksperyment FIRMS (istniejący kod)

| Plik | Rola |
|------|------|
| `clean-fire.py` | `fire-events` ⨝ `fire-assets` → `fire-events-assets.csv`; `search_start/end`, `max_dist_m = site_radius + loc_precision + 188 m |
| `clean-firms.py` | Łączy VIIRS (pliki `viirs*.csv`), MODIS, SNPP; buduje `overpass_utc` z `acq_date` + `acq_time` (UTC, zero-padding) |
| `cross-reference.py` | Dla każdego zdarzenia: okno czasowe, haversine, filtr confidence (VIIRS h/n lub MODIS ≥50), status lead time vs `first_disclosure_utc` + 3 h NRT |

Wyniki FIRMS **nie są zapisywane** do pliku w repozytorium — tylko `print()` na stdout.  
Ostatni znany wynik z analizy manualnej: **2/10** trafień (`MISSED_BY_SATELLITE` dla pozostałych w sensownym oknie/promieniu).

**Ryzyko:** zmiana `cross-reference.py` nie jest celem Etapu 1; nowe źródła mają iść przez adaptery i wspólny model `Observation`.

## 3. Dziesięć zdarzeń — porównanie z listą zamówioną

Oczekiwana lista (kolejność dowolna):

| # | Oczekiwany przypadek | `event_id` w repo | Zgodność |
|---|----------------------|-------------------|----------|
| 1 | Marywilska 44 / MIRBUD | `2024-05-12-mirbud-marywilska44` | tak |
| 2 | Anser Sochaczew (techniczny, bez ESPI lead) | `2025-07-20-anser-sochaczew` | tak |
| 3 | Dębica | `2023-08-20-debica-factory` | tak |
| 4 | Tarczyński Ujeździec | `2022-10-20-tarczynski-ujezdziec` | tak |
| 5 | Pfleiderer Baruth | `2019-01-04-pfleiderer-baruth` | tak |
| 6 | Wielton Wieluń | `2025-06-18-wielton-wielun` | tak |
| 7 | Agromet Lubań / Hydrotor | `2026-02-27-agromet-luban` | tak |
| 8 | Amica Wronki | `2017-11-09-amica-wronki` | tak |
| 9 | Stelmet Zielona Góra | `2020-07-21-stelmet-zielona-gora` | tak |
| 10 | LPP CTPark Bucharest West | `2025-06-29-lpp-bucharest-west` | tak |

**Różnica względem listy:** brak — dokładnie te same 10 wierszy w `data/fire-events.csv`.  
W `fire-assets.csv` są **dodatkowo** dwa aktywa nieużywane w 10 zdarzeniach: `lpp-ctpark-buw-ecom`, oraz pełna lista w `public-company-large-assets.csv` (poza zakresem tego etapu).

## 4. Pliki wejściowe — identyfikatory i pola

### `data/fire-events.csv` (10 wierszy)

Kolumny: `event_id`, `asset_id`, `latitude`, `longitude`, `event_start_utc`, `first_disclosure_utc`, `disclosure_source`.

Współrzędne: **EPSG:4326, kolejność `latitude`, `longitude`** (zgodne z FIRMS).

### `data/fire-assets.csv`

Kolumny m.in. `site_radius_m`, `loc_precision_m`, `crs`, `address`, `ticker`.

### `data/fire-events-assets.csv`

Połączenie + kolumny pochodne FIRMS: `search_start`, `search_end`, `max_dist_m`.

## 5. Brakujące pola (model zdarzenia wieloźródłowego)

Poniżej pola wymagane przez eksperyment retrospektywny vs stan w CSV:

| Pole | Stan w CSV |
|------|------------|
| `event_end_utc` | brak |
| `containment_utc` | brak |
| `first_local_text_utc` | brak |
| `first_official_psp_utc` | brak |
| `first_national_media_utc` | brak |
| `first_company_web_utc` | brak |
| `first_espi_utc` | tylko częściowo (`first_disclosure_utc` + `disclosure_source`; nie rozdziela ESPI vs media) |
| `fire_type` | brak |
| `indoor_outdoor` | brak |
| `roof_breached` | brak |
| `event_time_precision` | brak |
| `notes` | brak (część informacji tylko w `disclosure_source`) |

Szczegóły per zdarzenie: `config/historical_events.yaml` (bez wymyślania wartości).

## 6. Ryzyka metodologiczne

1. **ESPI vs inne ujawnienia:** `first_disclosure_utc` miesza ESPI, media lokalne i portal (np. LPP: media przed ESPI w jednym polu źródłowym).
2. **Anser:** brak emitenta giełdowego (pusty `ticker`); **nie wliczać** do recall lead time wobec ESPI.
3. **Amica 2017:** brak `event_start_utc`; `clean-fire` używa daty z `event_id` −12 h / +48 h — ryzyko przesunięcia okna satelitarnego.
4. **Pożary hal / zakładów:** duży pożar operacyjny ≠ duży piksel FRP w chwili przelotu (FIRMS 2/10).
5. **Strefy czasowe:** archiwum GIOŚ może używać CET przez cały rok — konwersja musi być jawnie udokumentowana i testowana (Etap 3).
6. **SEVIRI / duży piksel:** wiele aktywów w jednym pikselu — nie przypisywać automatycznie do jednego `asset_id`.
7. **MTG FCI:** tylko daty z realną dostępnością produktu; starsze zdarzenia → `source_not_available_for_event_date`.
8. **Sentinel-3:** klasyfikacja `no_overpass_during_fire` vs `valid_observation_no_FRP` jest krytyczna dla recall „obserwowalnych” zdarzeń.

## 7. Proponowane zmiany struktury (Etap 1 — szkielet)

```
config/historical_events.yaml
config/sources.yaml
config/storage.yaml     # ścieżki Cyfronet PLGrid
src/osiris_analysis/
  models/event.py
  models/observation.py
  taxonomy.py
  storage.py            # resolve ścieżek na /net/pr2/...
  sources/*.py          # adapters (stubs)
  matching/temporal.py, spatial.py, entity_linking.py
  analysis/             # stubs Etap 7+
docs/historical_multisource_experiment/
data/manifests/README.md  # konwencja; realne manifesty na Aresie
results/, reports/       # placeholdery w Git; artefakty na storage zespołu
tests/
```

**Dane eksperymentalne (poza benchmarkiem FIRMS w repo):** katalog projektu na storage zespołu  
`/net/pr2/projects/plgrid/plggziolko/osiris-analysis/` (`raw`, `interim`, `processed`, `manifests`, `results`, `reports/figures`).  
Laptop nie montuje `/net` — pobieranie i analiza przez **Ares** (SLURM); synchronizacja z laptopa przez `ssh athena` / `ssh ares`.  
Nadpisanie ścieżki: zmienna `OSIRIS_CYFRONET_DATA_ROOT` (testy, dev).

Istniejące skrypty FIRMS **pozostają w korzeniu**; adapter `sources/firms.py` tylko odwołuje się do `data/all-firms.csv` i statusów taksonomii.

## 8. Zależności i testy

- `requirements.txt`: numpy, pandas (bez pytest przed Etapem 1).
- Etap 1 dodaje: `pytest`, `pyyaml` (minimalnie).
- Testy: konwersja czasu, kolejność lat/lon, stałe taksonomii statusów.

## 9. Dokumentacja i wyniki

- `README.md` nie opisuje eksperymentu wieloźródłowego — uzupełnić w kolejnych etapach (`reports/historical_multisource_experiment.md`).
- Brak katalogów `results/` / `reports/` przed Etapem 1.

## 10. Następny krok (Etap 2 — propozycja)

Pełny adapter tekstowy lokalny + ręcznie zweryfikowany zapis źródeł (PSP, OSP, portale, urzędy) dla 10 zdarzeń; rozdzielenie `first_event_publication_utc` / `first_asset_link_utc` / `first_issuer_link_utc`; bez masowego pobierania satelitów ani GIOŚ bulk.