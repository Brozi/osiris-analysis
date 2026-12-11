# Sentinel-3 SLSTR — obserwowalność

Produkt oficjalny to SLSTR Level-2 FRP (NTC). Analiza termiczna L1B jest osobna i nie wchodzi do statusu FRP. Okno pożaru jest rzeczywiste, gdy w katalogu jest `event_end_utc` albo `active_flame_end_utc`. W tych dziesięciu zdarzeniach końca nie ma, więc okno główne to start + 4 h, a rozszerzone start + 12 h. Przelot z okna rozszerzonego nie zmienia braku przelotu w oknie głównym.

Próg kandydata termicznego jest ten sam co w etapie powietrza: robust z ≥ 4 na czystym pikselu S7 albo S7−S8 po końcu okna głównego. Jedna scena, bez wymogu dwóch godzin.

## Oficjalny produkt FRP

Żaden plik `frp_observations.csv` nie ma piksela FRP. `nearest_frp_distance_km` jest puste, nie 0. Archiwum FRP NTC zaczyna się 2020-08-08, a NRT EUMETSAT 2021-01-01. Amica, Pfleiderer i Stelmet mają `source_not_available_for_event_date`. To nie jest false negative.

| Zdarzenie | Status | FRP | Odległość |
| --- | --- | --- | --- |
| `2024-05-12-mirbud-marywilska44` | no_overpass_during_fire | false | puste |
| `2025-07-20-anser-sochaczew` | no_overpass_during_fire | false | puste |
| `2023-08-20-debica-factory` | no_overpass_during_fire | false | puste |
| `2022-10-20-tarczynski-ujezdziec` | no_overpass_during_fire | false | puste |
| `2019-01-04-pfleiderer-baruth` | source_not_available_for_event_date | false | puste |
| `2025-06-18-wielton-wielun` | no_overpass_during_fire | false | puste |
| `2026-02-27-agromet-luban` | observable_no_detection | false | puste |
| `2017-11-09-amica-wronki` | source_not_available_for_event_date | false | puste |
| `2020-07-21-stelmet-zielona-gora` | source_not_available_for_event_date | false | puste |
| `2025-06-29-lpp-bucharest-west` | event_time_uncertain | false | puste |

## Obserwowalność w oknie pożaru

| Zdarzenie | Okno | Observable | Detected |
| --- | --- | --- | --- |
| `2024-05-12-mirbud-marywilska44` | assumed | false | not_evaluable |
| `2025-07-20-anser-sochaczew` | assumed | false | not_evaluable |
| `2023-08-20-debica-factory` | assumed | false | not_evaluable |
| `2022-10-20-tarczynski-ujezdziec` | assumed | false | not_evaluable |
| `2019-01-04-pfleiderer-baruth` | assumed | unknown | not_evaluable |
| `2025-06-18-wielton-wielun` | assumed | false | not_evaluable |
| `2026-02-27-agromet-luban` | assumed | true | false |
| `2017-11-09-amica-wronki` | unknown | unknown | not_evaluable |
| `2020-07-21-stelmet-zielona-gora` | assumed | unknown | not_evaluable |
| `2025-06-29-lpp-bucharest-west` | unknown | unknown | not_evaluable |

Marywilska: w 2024-05-12 01:30–05:30Z nie ma przelotu nad aktywem. `observable_during_fire` = false, `detected_during_fire` = not_evaluable, `primary_status` = no_overpass_during_fire.

## Analiza termiczna

Kandydat termiczny dotyczy scen po oknie głównym, z czystym pikselem i robust z ≥ 4. Piksel pod chmurą oraz scena sprzed startu zostają poza tą klasą. Brak siatki albo nieznany start daje not_evaluable.

| Zdarzenie | Kandydat po oknie |
| --- | --- |
| `2024-05-12-mirbud-marywilska44` | false |
| `2025-07-20-anser-sochaczew` | not_evaluable |
| `2023-08-20-debica-factory` | not_evaluable |
| `2022-10-20-tarczynski-ujezdziec` | false |
| `2019-01-04-pfleiderer-baruth` | false |
| `2025-06-18-wielton-wielun` | false |
| `2026-02-27-agromet-luban` | not_evaluable |
| `2017-11-09-amica-wronki` | not_evaluable |
| `2020-07-21-stelmet-zielona-gora` | not_evaluable |
| `2025-06-29-lpp-bucharest-west` | not_evaluable |

## Po oknie głównym

Poniższe obserwacje są późniejsze niż start + 4 h i wcześniejsze niż start + 12 h. Status okna pożaru zostaje taki, jaki wyszedł z przelotów wewnątrz tych czterech godzin.

| Zdarzenie | Obserwacja po oknie |
| --- | --- |
| `2024-05-12-mirbud-marywilska44` | true |
| `2025-07-20-anser-sochaczew` | true |
| `2023-08-20-debica-factory` | false |
| `2022-10-20-tarczynski-ujezdziec` | true |
| `2019-01-04-pfleiderer-baruth` | true |
| `2025-06-18-wielton-wielun` | true |
| `2026-02-27-agromet-luban` | false |
| `2017-11-09-amica-wronki` | false |
| `2020-07-21-stelmet-zielona-gora` | false |
| `2025-06-29-lpp-bucharest-west` | false |

## Metryki

- operational_recall = 0/10 (detekcje / wszystkie zdarzenia).
- conditional_recall = 0/1 (detekcje / zdarzenia obserwowalne).
- observability_rate = 1/10 (obserwowalne / wszystkie zdarzenia).

Jedynym zdarzeniem z ważną obserwacją w oknie pożaru jest Agromet. Stąd mianownik conditional_recall wynosi 1.

## Osie czasu

### `2024-05-12-mirbud-marywilska44`

| Czas UTC | Rola | Położenie |
| --- | --- | --- |
| 2024-05-11T19:41:40Z | frp_overpass | before_fire |
| 2024-05-11T19:41:57Z | frp_overpass | before_fire |
| 2024-05-11T19:41:57Z | thermal_s7 | before_fire |
| 2024-05-11T20:20:27Z | frp_overpass | before_fire |
| 2024-05-11T20:20:27Z | thermal_s7 | before_fire |
| 2024-05-11T20:20:36Z | frp_overpass | before_fire |
| 2024-05-11T21:19:39Z | frp_overpass | before_fire |
| 2024-05-11T21:22:39Z | frp_overpass | before_fire |
| 2024-05-12T01:30:00Z | fire_start | start |
| 2024-05-12T05:30:00Z | fire_window_end | assumed |
| 2024-05-12T07:46:34Z | frp_overpass | post_fire |
| 2024-05-12T07:49:34Z | frp_overpass | post_fire |
| 2024-05-12T08:25:30Z | frp_overpass | post_fire |
| 2024-05-12T08:28:49Z | frp_overpass | post_fire |
| 2024-05-12T08:28:49Z | thermal_s7 | post_fire |
| 2024-05-12T09:30:19Z | frp_overpass | post_fire |
| 2024-05-12T09:30:19Z | thermal_s7 | post_fire |
| 2024-05-12T09:30:33Z | frp_overpass | post_fire |
| 2024-05-12T10:06:29Z | frp_overpass | post_fire |
| 2024-05-12T10:09:29Z | frp_overpass | post_fire |
| 2024-05-12T13:30:00Z | extended_window_end | extended |

### `2025-07-20-anser-sochaczew`

| Czas UTC | Rola | Położenie |
| --- | --- | --- |
| 2025-07-20T08:35:29Z | frp_overpass | before_fire |
| 2025-07-20T08:38:48Z | frp_overpass | before_fire |
| 2025-07-20T09:17:10Z | frp_overpass | before_fire |
| 2025-07-20T09:17:11Z | frp_overpass | before_fire |
| 2025-07-20T10:16:28Z | frp_overpass | before_fire |
| 2025-07-20T12:15:00Z | fire_start | start |
| 2025-07-20T16:15:00Z | fire_window_end | assumed |
| 2025-07-20T18:59:06Z | frp_overpass | post_fire |
| 2025-07-20T19:02:06Z | frp_overpass | post_fire |
| 2025-07-20T20:04:23Z | frp_overpass | post_fire |
| 2025-07-20T20:04:24Z | frp_overpass | post_fire |
| 2025-07-20T20:42:47Z | frp_overpass | post_fire |
| 2025-07-20T20:43:06Z | frp_overpass | post_fire |
| 2025-07-21T00:15:00Z | extended_window_end | extended |

### `2023-08-20-debica-factory`

| Czas UTC | Rola | Położenie |
| --- | --- | --- |
| 2023-08-20T19:08:38Z | frp_overpass | before_fire |
| 2023-08-20T19:11:38Z | frp_overpass | before_fire |
| 2023-08-20T19:50:01Z | frp_overpass | before_fire |
| 2023-08-20T19:50:01Z | thermal_s7 | before_fire |
| 2023-08-20T19:50:28Z | frp_overpass | before_fire |
| 2023-08-20T20:00:00Z | fire_start | start |
| 2023-08-20T20:49:37Z | frp_overpass | during_fire |
| 2023-08-20T20:52:37Z | frp_overpass | during_fire |
| 2023-08-21T00:00:00Z | fire_window_end | assumed |
| 2023-08-21T07:55:23Z | frp_overpass | post_fire |
| 2023-08-21T07:58:23Z | frp_overpass | post_fire |
| 2023-08-21T08:00:00Z | extended_window_end | extended |

### `2022-10-20-tarczynski-ujezdziec`

| Czas UTC | Rola | Położenie |
| --- | --- | --- |
| 2022-10-20T08:03:00Z | frp_overpass | before_fire |
| 2022-10-20T08:06:00Z | frp_overpass | before_fire |
| 2022-10-20T09:04:47Z | frp_overpass | before_fire |
| 2022-10-20T09:08:11Z | frp_overpass | before_fire |
| 2022-10-20T09:08:11Z | thermal_s7 | before_fire |
| 2022-10-20T09:46:58Z | frp_overpass | before_fire |
| 2022-10-20T09:46:58Z | thermal_s7 | before_fire |
| 2022-10-20T09:46:59Z | frp_overpass | before_fire |
| 2022-10-20T13:36:00Z | fire_start | start |
| 2022-10-20T17:36:00Z | fire_window_end | assumed |
| 2022-10-20T19:28:54Z | frp_overpass | post_fire |
| 2022-10-20T19:31:54Z | frp_overpass | post_fire |
| 2022-10-20T20:33:19Z | frp_overpass | post_fire |
| 2022-10-20T20:33:19Z | thermal_s7 | post_fire |
| 2022-10-20T20:33:41Z | frp_overpass | post_fire |
| 2022-10-20T21:09:53Z | frp_overpass | post_fire |
| 2022-10-20T21:12:53Z | frp_overpass | post_fire |
| 2022-10-21T01:36:00Z | extended_window_end | extended |

### `2019-01-04-pfleiderer-baruth`

| Czas UTC | Rola | Położenie |
| --- | --- | --- |
| 2019-01-04T22:38:00Z | fire_start | start |
| 2019-01-05T02:38:00Z | fire_window_end | assumed |
| 2019-01-05T09:28:16Z | thermal_s7 | post_fire |
| 2019-01-05T10:38:00Z | extended_window_end | extended |

### `2025-06-18-wielton-wielun`

| Czas UTC | Rola | Położenie |
| --- | --- | --- |
| 2025-06-17T19:16:27Z | frp_overpass | before_fire |
| 2025-06-17T19:19:27Z | frp_overpass | before_fire |
| 2025-06-17T19:58:06Z | frp_overpass | before_fire |
| 2025-06-17T19:58:06Z | thermal_s7 | before_fire |
| 2025-06-17T19:58:12Z | frp_overpass | before_fire |
| 2025-06-17T20:57:27Z | frp_overpass | before_fire |
| 2025-06-17T21:00:27Z | frp_overpass | before_fire |
| 2025-06-17T22:41:00Z | fire_start | start |
| 2025-06-18T02:41:00Z | fire_window_end | assumed |
| 2025-06-18T08:03:06Z | frp_overpass | post_fire |
| 2025-06-18T08:06:06Z | frp_overpass | post_fire |
| 2025-06-18T09:05:21Z | frp_overpass | post_fire |
| 2025-06-18T09:08:46Z | frp_overpass | post_fire |
| 2025-06-18T09:08:46Z | thermal_s7 | post_fire |
| 2025-06-18T09:47:02Z | frp_overpass | post_fire |
| 2025-06-18T09:47:02Z | thermal_s7 | post_fire |
| 2025-06-18T09:47:06Z | frp_overpass | post_fire |
| 2025-06-18T10:41:00Z | extended_window_end | extended |

### `2026-02-27-agromet-luban`

| Czas UTC | Rola | Położenie |
| --- | --- | --- |
| 2026-02-27T17:20:00Z | fire_start | start |
| 2026-02-27T19:44:02Z | frp_overpass | during_fire |
| 2026-02-27T19:47:02Z | frp_overpass | during_fire |
| 2026-02-27T20:48:49Z | frp_overpass | during_fire |
| 2026-02-27T20:49:19Z | frp_overpass | during_fire |
| 2026-02-27T21:20:00Z | fire_window_end | assumed |
| 2026-02-27T21:25:01Z | frp_overpass | post_fire |
| 2026-02-27T21:28:01Z | frp_overpass | post_fire |
| 2026-02-28T05:20:00Z | extended_window_end | extended |

### `2017-11-09-amica-wronki`

| Czas UTC | Rola | Położenie |
| --- | --- | --- |

### `2020-07-21-stelmet-zielona-gora`

| Czas UTC | Rola | Położenie |
| --- | --- | --- |
| 2020-07-21T19:00:00Z | fire_start | start |
| 2020-07-21T23:00:00Z | fire_window_end | assumed |
| 2020-07-22T07:00:00Z | extended_window_end | extended |

### `2025-06-29-lpp-bucharest-west`

| Czas UTC | Rola | Położenie |
| --- | --- | --- |
| 2025-06-29T08:23:30Z | frp_overpass | time_unknown |
| 2025-06-29T08:23:30Z | thermal_s7 | time_unknown |
| 2025-06-29T08:24:05Z | frp_overpass | time_unknown |
| 2025-06-29T09:20:20Z | frp_overpass | time_unknown |
| 2025-06-29T09:23:20Z | frp_overpass | time_unknown |
| 2025-06-29T19:02:16Z | frp_overpass | time_unknown |
| 2025-06-29T19:05:16Z | frp_overpass | time_unknown |
| 2025-06-29T19:40:59Z | frp_overpass | time_unknown |
| 2025-06-29T19:44:52Z | frp_overpass | time_unknown |
| 2025-06-29T19:44:52Z | thermal_s7 | time_unknown |
| 2025-06-29T20:43:15Z | frp_overpass | time_unknown |
| 2025-06-29T20:46:15Z | frp_overpass | time_unknown |
| 2025-06-30T07:54:54Z | frp_overpass | time_unknown |
| 2025-06-30T07:57:54Z | frp_overpass | time_unknown |
