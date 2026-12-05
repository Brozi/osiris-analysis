# Etap 4 — SEVIRI FRP-PIXEL

Produkt: LSA SAF MSG FRP-PIXEL (LSA-502), HDF5, pełny dysk MSG, slot co 15 minut. Paczka zweryfikowana (`verify_package.py` PASS). SHA-256 zipa: `e984bb3499a47b0206fc7cc64840c07f01f73c2569092bd2a9a104b5e4f7639c`. Surowe pliki są na storage zespołu, nie w git.

`observation_utc` to początek slotu. Skan nad Polską jest około 10–13 minut później. Lead time jest pusty, bo w promieniu analizy nie ma potwierdzonego FRP, więc nie ma czego porównać z ESPI.

Promień to dwa pełne piksele (11,2–13,9 km). Piksel nad Polską ma około 3,4–3,8 × 5,6–6,9 km. Pożar nie jest przypisywany do jednego aktywa tylko dlatego, że leży w tym pikselu.

| Zdarzenie | Status najbliższego piksela | Chmura / negatyw / nieprzetworzony (sloty) | Pozytyw w promieniu |
| --- | --- | --- | --- |
| `2024-05-12-mirbud-marywilska44` | valid_observation_negative | 1 / 72 / 0 | 0 |
| `2025-07-20-anser-sochaczew` | valid_observation_negative | 44 / 29 / 0 | 0 |
| `2023-08-20-debica-factory` | valid_observation_negative | 0 / 73 / 0 | 0 |
| `2022-10-20-tarczynski-ujezdziec` | valid_observation_negative | 15 / 57 / 0 | 0 |
| `2019-01-04-pfleiderer-baruth` | not_processed_water_edge | 0 / 0 / 72 | 0 |
| `2025-06-18-wielton-wielun` | valid_observation_negative | 18 / 54 / 0 | 0 |
| `2026-02-27-agromet-luban` | valid_observation_negative | 0 / 72 / 0 | 0 |
| `2017-11-09-amica-wronki` | cloud_obscured | 85 / 0 / 0 | 0 |
| `2020-07-21-stelmet-zielona-gora` | valid_observation_negative | 14 / 58 / 0 | 0 |
| `2025-06-29-lpp-bucharest-west` | not_processed_water_edge | 0 / 0 / 97 | 0 |

Amica: najbliższy piksel zachmurzony we wszystkich 85 slotach. Status `cloud_obscured`, nie negatyw.

Baruth i LPP: najbliższy piksel to brzeg wody i nie był przetwarzany (LPP: 94 z 97 slotów; 3 to odblask słońca). Detekcji nie próbowano.

Stelmet: 72 z 73 slotów. Brak 2020-07-21 20:45Z w archiwum LSA SAF jest `missing_product` dla 24 pikseli tego slotu, nie negatywem. W pozostałych slotach najbliższy piksel był przetwarzany i nie ma FRP.

Dębica: zero pozytywów. Jeden piksel o 16:30Z, 5,5 km od fabryki, dostał klasę potencjalnego pożaru odrzuconego testem tła. Start pożaru jest 20:00Z. To nie jest detekcja i nie ma lead time.

Marywilska: najbliższy piksel jest przetwarzany (72 sloty negatyw, 1 chmura). Sześć z 26 pikseli w promieniu ma flagę nieprzetworzonego terenu miejskiego. W promieniu nie ma FRP.

Anser: najbliższy piksel ma 44 sloty chmur i 29 slotów ważnego negatywu. Status zdarzenia to negatyw, bo część slotów była przetwarzana. Chmurne sloty zostają `cloud_obscured` wiersz po wierszu.

Pozostałe zdarzenia z ważnym negatywem najbliższego piksela: Tarczyński, Wielton, Agromet. Żadne nie ma potwierdzonego FRP w promieniu.

Inne aktywa z katalogu w promieniu dwóch pikseli, bez przypisania pożaru:

- `2024-05-12-mirbud-marywilska44`: warimpex-intercontinental-warsaw:9.9km;echo-galeria-mlociny:6.2km
- `2025-07-20-anser-sochaczew`: boryszew-skok:1.0km
- `2023-08-20-debica-factory`: sniezka-pustkow:12.3km;sniezka-zawada-logistics:6.2km
- `2020-07-21-stelmet-zielona-gora`: modivo-nowy-kisielin-k1:2.1km
- `2025-06-29-lpp-bucharest-west`: lpp-ctpark-buw-ecom:0.2km

Lista sąsiadów zostaje listą. Pożar zostaje przy zdarzeniu z katalogu pożarów. Punkt Boryszew ERG w Sochaczewie (`centroid_to_verify`) leży 1 km od Anser. Magazyn MODIVO leży 2 km od Stelmet. Druga hala LPP leży 0,2 km od hali z komunikatu.
