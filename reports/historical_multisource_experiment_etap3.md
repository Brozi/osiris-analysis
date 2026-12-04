# Etap 3 — jakość powietrza

Te same 10 zdarzeń. GIOŚ dla Polski, EEA i katalog UBA dla Baruth. Wiatru na wybranych stanowiskach nie było, więc żaden przypadek nie jest `positive_downwind`.

Archiwum GIOŚ jest w UTC+01 przez cały rok, także latem. Test: 12 maja 2024, 15:00 w pliku GIOŚ to 14:00 UTC, a nie 13:00 UTC jak w Europe/Warsaw. Godzinowe dane EEA dla Luckenwalde też są w UTC+01.

Kandydat, zgodnie z progiem wstępnym: robust z >= 4 oraz co najmniej dwie kolejne godziny, w oknie 0–24 h od startu i w promieniu 25 km. Progi 3, 4 i 5 są w CSV. Dni kontrolne to 14 dób przed startem, ta sama godzina. Przy mniej niż pięciu wartościach w tej godzinie z-score nie jest liczony.

Statusy: positive_wind_unknown 2, negative_with_valid_station 5, no_nearby_station 1, source_unavailable 1, not_scored_short_baseline 1.

| Zdarzenie | Status | Najbliższa stacja | Co przekroczyło próg 4 |
| --- | --- | --- | --- |
| `2024-05-12-mirbud-marywilska44` | positive_wind_unknown | Warszawa, ul. Kondratowicza, 4033 m | NO2 Warszawa, ul. Kondratowicza (4033 m, z=12.36, 3 h) |
| `2025-07-20-anser-sochaczew` | negative_with_valid_station | Granica, KPN, 19686 m | — |
| `2023-08-20-debica-factory` | negative_with_valid_station | Dębica, ul.Grottgera, 2347 m | — |
| `2022-10-20-tarczynski-ujezdziec` | negative_with_valid_station | Trzebnica, ul. 3 Maja, 13762 m | — |
| `2019-01-04-pfleiderer-baruth` | not_scored_short_baseline | DEBB109 Luckenwalde, 23400 m | — |
| `2025-06-18-wielton-wielun` | negative_with_valid_station | Wieluń, ul. POW, 1698 m | — |
| `2026-02-27-agromet-luban` | positive_wind_unknown | Lubań, ul. Ludowa, 1494 m | PM10 Czerniawa (23428 m, z=14.37, 3 h) |
| `2017-11-09-amica-wronki` | no_nearby_station | — | — |
| `2020-07-21-stelmet-zielona-gora` | negative_with_valid_station | Zielona Góra ul. Krótka, 3169 m | — |
| `2025-06-29-lpp-bucharest-west` | source_unavailable | — | — |

Marywilska: PM2.5 na Tołstoja (6,6 km) podnosi się od 02:00 UTC, czyli około pół godziny po alarmie i przed ESPI. NO2 na Kondratowicza (4,0 km) przekracza próg wieczorem, też przed ESPI o 21:59 czasu lokalnego. Najbliższy PM10 na Kondratowicza progu dwóch godzin nie łamie. Wiatru brak.

Agromet: stacja w Lubaniu, 1,5 km, nie przekracza z=3. Próg 4 wypada w Czerniawie, 23,4 km, przy stężeniu PM10 około 21–26 µg/m³. To jest kandydat reguły, nie przypisanie dymu do malarni.

Dębica, 2,3 km: z dochodzi do około 3,7–3,9, więc próg 3 pada, a próg 4 nie. Wieluń ma tylko PM10 dobowe, z doby zdarzenia około 0,2. Anser, Tarczyński i Stelmet mają stację w 25 km i nie łamią progu 4.

Amica: brak stacji w 25 km na liście działających stacji. Pfleiderer: Luckenwalde 23,4 km, stacja ruszyła 1 stycznia 2019, więc baseline jest za krótki. LPP: bez współrzędnych stacji rumuńskich nie liczono odległości.

Surowe JSON GIOŚ i parquet EEA są na storage zespołu, nie w git.
