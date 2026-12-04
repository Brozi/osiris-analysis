# Etap 2 — tekst lokalny i ESPI

Zakres: te same 10 zdarzeń. Bez pobierania SEVIRI, FCI, SLSTR i GIOŚ.
Źródła są ręcznie sprawdzonymi cytowaniami (URL, wydawca, znacznik czasu, skrót faktu).
Pełnych HTML nie archiwizowano. Czas kwerendy: 2026-12-04T21:30:00Z. Rekordów tekstowych: 21.

## Reguły

- `publication_minute` — na stronie widać datę i godzinę publikacji. Tylko taka para (tekst i ESPI) dostaje lead time w minutach.
- `last_modified` — widać czas aktualizacji, nie pierwotnej publikacji. Jeżeli ta aktualizacja jest wcześniejsza niż ESPI, werdykt to `yes_upper_bound` (tekst istniał najpóźniej wtedy). Lead time zostaje pusty.
- `date_only` / `date_inferred` — sama data. Werdykt „wcześniej” jest możliwy tylko wobec innego dnia kalendarzowego. Tego samego dnia wynik to `unknown`.
- `minute_conflict` — dwa zegary publikacji ESPI się różnią. Lead time pusty. „Wcześniej” tylko wtedy, gdy tekst jest przed oboma zegarami.
- Link do aktywa nie jest linkiem do emitenta. Hala w CTPark bez nazwy LPP oraz Agromet ZEHS bez nazwy Hydrotor zostają przy aktywie.
- Anser nie wchodzi do licznika ESPI (`excluded`).
- Czas alarmu PSP cytowany w artykule jest czasem zdarzenia, nie czasem publikacji komunikatu PSP. `first_official_psp_utc` zostaje puste, jeśli nie ma osobnej publikacji PSP z godziną.

## Liczniki

Benchmark ESPI: 9 zdarzeń (Anser wyłączony).
Porównywalne ESPI (minuta, konflikt minut albo data bez godziny): 6.
Bez odnalezionego ESPI: 3.

Wśród porównywalnych:

- tekst przed ESPI (`yes` lub `yes_upper_bound`): 5
- link do aktywa przed ESPI: 5
- link do emitenta przed ESPI (`yes` lub `yes_upper_bound`): 4
- brak rozstrzygnięcia (`unknown`): tekst 1, aktywo 1, emitent 1

Lead time w minutach, tylko `publication_minute` wobec `publication_minute`:

- aktywo: 735, 778, 1412; mediana 778; n=3
- emitent: 778, 1397; mediana 1087.5; n=2

## Tabela

| Zdarzenie | ESPI | Tekst wcześniej | Aktywo wcześniej | Emitent wcześniej | Lead aktywa (min) | Lead emitenta (min) |
| --- | --- | --- | --- | --- | --- | --- |
| `2024-05-12-mirbud-marywilska44` | minute | yes | yes | yes_upper_bound | 735 | — |
| `2025-07-20-anser-sochaczew` | excluded | not_applicable | not_applicable | not_applicable | — | — |
| `2023-08-20-debica-factory` | date_only | yes | yes | yes | — | — |
| `2022-10-20-tarczynski-ujezdziec` | minute | yes | yes | yes | 778 | 778 |
| `2019-01-04-pfleiderer-baruth` | not_located | not_applicable | not_applicable | not_applicable | — | — |
| `2025-06-18-wielton-wielun` | minute | unknown | unknown | unknown | — | — |
| `2026-02-27-agromet-luban` | minute_conflict | yes | yes | not_shown | — | — |
| `2017-11-09-amica-wronki` | not_located | not_applicable | not_applicable | not_applicable | — | — |
| `2020-07-21-stelmet-zielona-gora` | not_located | not_applicable | not_applicable | not_applicable | — | — |
| `2025-06-29-lpp-bucharest-west` | minute | yes | yes | yes | 1412 | 1397 |

`not_applicable` — brak porównywalnego ESPI albo zdarzenie wyłączone z benchmarku.
`not_shown` — w sprawdzonym zestawie nie ma wcześniejszego linku tego typu.
`unknown` — znacznik czasu nie pozwala rozstrzygnąć (najczęściej ta sama data bez godziny).
`yes_upper_bound` — rozstrzyga czas modyfikacji, nie pierwotna publikacja.

## Czego ten etap nie robi

Nie pobiera archiwów satelitarnych ani GIOŚ. Nie traktuje braku rekordu w tym zestawie jako dowodu, że żaden tekst nie istniał. Nie nadpisuje pustego `event_start_utc` dla Amiki i LPP, bo cytowane materiały nie podają godziny początku ognia.
