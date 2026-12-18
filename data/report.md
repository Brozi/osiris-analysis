# Raport końcowy — Baza lokalizacji i źródeł monitoringu OSIRIS online

Data wygenerowania: 2026-12-18

## 1. Podsumowanie lokalizacji (244 obiekty)

Wszystkie **244** obiekty z pliku wejściowego `input_objects_original.csv` zostały zachowane bez zmiany identyfikatorów (`object_id`) i w oryginalnej kolejności.

| Status weryfikacji (`verification_status`) | Liczba obiektów | Opis |
|---|---:|---|
| `confirmed_exact_site` | **194** | Potwierdzona dokładna lokalizacja zakładu / obiektu |
| `confirmed_site_approx` | **17** | Potwierdzona lokalizacja przybliżona w obrębie kompleksu |
| `to_verify` | **21** | Wymaga weryfikacji (głównie status giełdowy/własnościowy lub niepewny obiekt) |
| `approximate_locality` | **3** | Zidentyfikowano wyłącznie miejscowość (brak dokładnego punktu obiektu) |
| `unresolved` | **6** | Lokalizacja nierozstrzygnięta (`latitude = NULL`, `longitude = NULL`) |
| `excluded_not_public` | **3** | Obiekty Indykpol (wykluczone jako spółka niepubliczna; lokalizacje potwierdzone) |
| **Razem** | **244** | **211 potwierdzonych lokalizacji** (+ 3 potwierdzone lokalizacyjnie, wykluczone niepubliczne) |

### Lista lokalizacji niepewnych, przybliżonych i nierozstrzygniętych (30 obiektów)

**Nierozstrzygnięte (`unresolved`, 6 obiektów — brak współrzędnych):**
1. `tauron-ec-bierun` (Tauron Polska Energia / TPE) — TAURON Ciepło nie wykazuje Zakładu Wytwarzania w Bieruniu (adres i współrzędne `NULL`; zachowano powiat bieruńsko-lędziński / woj. śląskie z wejścia).
2. `tarczynski-slawoszowice` (Tarczyński / TAR) — brak potwierdzenia zakładu w Sławoszowicach/Słabocinie (`region = NULL`).
3. `pekabex-mrowla` (Pekabex / PBX) — brak potwierdzenia fabryki w Mrowli (`region = NULL`).
4. `pepco-polskich-centre` (Pepco Group / PCO) — rekord nie wskazuje konkretnego centrum dystrybucyjnego (`region = NULL`).
5. `cognor-chorzow` (Cognor / COG) — brak potwierdzenia aktywnego centrum dystrybucyjnego stali w Chorzowie (`region = NULL`).
6. `serinus` (rekord kontrolny / SEN) — brak instalacji wydobywczych w Polsce (`region = NULL`).

**Przybliżona miejscowość (`approximate_locality`, 3 obiekty):**
1. `orlen-ekspedyt-barnowko` (ORLEN / PKN) — brak punktu bocznicy ekspedytu w OSM; współrzędne miejscowości Barnówko.
2. `lpp-tczew` (LPP / LPP) — planowane Fulfillment Center Tczew (oddanie planowane na Q1 2027); przybliżenie na miejscowość/strefę.
3. `dino-morawica` (Dino Polska / DNP) — brak potwierdzonego numeru adresowego w Chałupkach (gm. Morawica).

**Do weryfikacji (`to_verify`, 21 obiektów):**
- **Status lokalizacyjny / operacyjny (8):** `dino-piotrkow` (historyczny wynajem przy ul. Logistycznej 18 zastąpiony przez CD Wolbórz w 2019 r.; obecnie hub Allegro), `dino-zawiercie` (planowane/budowane CD), `debica-dr-jana` (nie potwierdzono odrębnego adresu dla „kompleksu drugiego”), `gobarto-kobylin` (mroźnia w Starym Kobylinie, myląca nazwa „Kobylniki”), `esotiq-gdansk-budowlanych` (siedziba/biuro bez potwierdzonego magazynu), `wawel-niezdow` (brak odrębnego numeru adresowego w Niezdowie), `mobruk-walbrzych` (przeniesienie/ograniczenie działalności po wyroku NSA z marca 2025 r.).
- **Status giełdowy / własnościowy (14 — w tym 1 wspólny z powyższymi):** `tauron-nowy-bierun`, `qemetica-janikowo`, `qemetica-inowroclaw`, `qemetica-bydgoszcz`, `alumetal-kety`, `boryszew-impexmetal-konin`, `tim-3lp-siechnice`, `pelion-lodz`, `farmacol-katowice`, `morele-sosnowiec`, `xkom-czestochowa`, `panova-zaczernie`, `panova-klodzko-1`, `echo-libero-katowice`.

## 2. Podsumowanie źródeł monitoringu i pokrycia

- **Unikalne źródła w `monitoring_sources.csv`:** **574** (po scaleniu **26** grup duplikatów między częściami A i B oraz dodaniu 2 zweryfikowanych linków lokalnych KM PSP).
- **Zweryfikowane HTTP 200:** **482** / 574 (**84,0%**).
- **Zweryfikowane HTTP 200 z `monitoring_feasibility != low` (nadające się do automatycznego monitoringu HTML/RSS):** **447** / 574 (**77,9%**).
- **Źródła z aktywnym kanałem RSS/Atom:** **176** / 574 (**30,7%**).
- **Niezweryfikowane lub zablokowane HTTP (`http_status != 200`):** **92** źródła (71× HTTP 400 — głównie Facebook, 7× HTTP 403 — WAF, 1× HTTP 429, 5× błąd TLS/połączenia `ERROR`, 8× `NULL`). Wszystkie mają `monitoring_feasibility = low`.
- **Relacje obiekt–źródło (`object_source_mapping.csv`):** **7 659** unikalnych par (po uzupełnieniu przypisań wspólnych źródeł ogólnopolskich i firmowych do wszystkich odpowiednich obiektów).
- **Frazy wyszukiwania (`object_search_queries.csv`):** **1 200** zapytań (1 199 w języku polskim, 1 w języku angielskim dla `serinus`).

### Pokrycie źródłami `high priority`

- **Wariant ścisły (`priority = high` ORAZ `http_status = 200` ORAZ `monitoring_feasibility != low`):** **239 / 244** obiektów ma co najmniej 3 takie źródła (wśród nich minimum: **7**, mediana: **8**, maksimum: **11**).
- **Wariant bez wymogu weryfikacji HTTP (`priority = high`):** **239 / 244** obiektów (wynik identyczny — jedynymi obiektami poniżej progu 3 źródeł są 5 obiektów z `region = NULL`).

### Obiekty ze słabym pokryciem informacyjnym (<3 źródła high priority)

1. `tarczynski-slawoszowice` — **0** źródeł `high` (3 zweryfikowane źródła firmowe/ESPI); przyczyna: brak ustalonej lokalizacji (`region = NULL`).
2. `pekabex-mrowla` — **0** źródeł `high` (3 zweryfikowane źródła firmowe/ESPI); przyczyna: brak ustalonej lokalizacji (`region = NULL`).
3. `pepco-polskich-centre` — **0** źródeł `high` (3 zweryfikowane źródła firmowe/ESPI); przyczyna: brak wskazanego konkretnego magazynu (`region = NULL`).
4. `cognor-chorzow` — **0** źródeł `high` (3 zweryfikowane źródła firmowe/ESPI); przyczyna: brak potwierdzenia aktywnego zakładu (`region = NULL`).
5. `serinus` — **0** źródeł `high` (2 zweryfikowane źródła firmowe/ESPI); przyczyna: rekord kontrolny, brak instalacji w Polsce (`region = NULL`).

*Uwaga dodatkowa:* `tauron-ec-bierun` ma `verification_status = unresolved` (brak adresu i współrzędnych), jednak zachował w tabeli przypisanie do powiatu bieruńsko-lędzińskiego (woj. śląskie), stąd formalnie ma 8 regionalnych/powiatowych źródeł `high priority`. Do czasu rozstrzygnięcia istnienia obiektu pokrycie to ma charakter wyłącznie terytorialny.

### Źródła obsługujące największą liczbę obiektów

| `source_id` | Nazwa źródła | Liczba obiektów | Priorytet | HTTP | Wykonalność |
|---|---|---:|---|---|---|
| `nat-pap-espi` | PAP Biznes — komunikaty ESPI | 241 | medium | 200 | high |
| `espi-gpw` | GPW — komunikaty i aktualności | 241 | low | 200 | medium |
| `nat-bankier-espi` | Bankier.pl — Komunikaty ESPI | 241 | low | 200 | medium |
| `nat-remiza` | Remiza.pl — portal strażacki | 239 | high | 200 | high |
| `nat-strazacki` | Strazacki.pl — portal pożarniczy | 239 | high | 200 | high |
| `psp-kg` | Komenda Główna PSP | 239 | medium | 200 | high |
| `nat-rcb` | Rządowe Centrum Bezpieczeństwa (RCB) | 239 | medium | 200 | medium |
| `nat-tvn24` | TVN24.pl | 239 | medium | 200 | high |
| `nat-rmf24` | RMF24.pl | 239 | medium | 200 | medium |

Źródła ESPI obejmują 241 obiektów, bez 3 obiektów Indykpol oznaczonych jako niepubliczne. Pozostałe źródła ogólnopolskie obejmują 239 obiektów, czyli wszystkie poza 5 obiektami bez ustalonej lokalizacji. Po źródłach ogólnopolskich najwięcej obiektów obsługują źródła wojewódzkie, przede wszystkim KW PSP, media regionalne i rozgłośnie regionalne; największe z nich to źródła woj. śląskiego (48 obiektów).

## 3. Główne ograniczenia automatycznego monitoringu

1. **Media społecznościowe (Facebook i X):** 106 profili FB/X (głównie oficjalnych jednostek PSP i RCB, potwierdzonych linkami na `gov.pl`) wymaga logowania lub płatnego API; Facebook zwraca HTTP 400 dla żądań automatycznych, a X ogranicza publiczny odczyt HTML (`monitoring_feasibility = low`).
2. **Blokady WAF (HTTP 403) i limity żądań (HTTP 429):** Część portali lokalnych (zwłaszcza serwisy Polska Press / `*.naszemiasto.pl`, `dziennikzachodni.pl`, `112tychy.pl`, `glosmilicza.pl`, `krakow112.pl`, `grupaazoty.com`) blokuje automatyczne odpytywanie. Nie obchodzono zabezpieczeń; odrzucono niezweryfikowane subdomeny `naszemiasto.pl`, a pozostałe oznaczono `monitoring_feasibility = low`.
3. **Błędy TLS/SSL:** 5 stron (m.in. `mobruk.pl`, `ambra.com.pl`, WCZK Śląskie `katowice.uw.gov.pl`, WCZK Małopolskie `malopolska.uw.gov.pl`) zwróciło błędy połączenia/certyfikatu z poziomu środowiska weryfikacyjnego — oznaczono jako niezweryfikowane (`http_status = ERROR`, `monitoring_feasibility = low`).
4. **Brak kanałów RSS w serwisach PSP na `gov.pl`:** Komendy powiatowe/miejskie i wojewódzkie PSP na `gov.pl` nie udostępniają RSS/API — wymagają okresowego parsowania HTML stron aktualności (`monitoring_feasibility = medium/high`).
5. **Źródła ogólnopolskie i ESPI mają niską czułość lokalną lub opóźnienie:** Komunikaty spółek i ESPI pojawiają się znacznie później niż doniesienia lokalnych PSP/OSP i portali powiatowych, dlatego pełnią rolę źródeł potwierdzających (`priority = low/medium`).
6. **Obiekty bez ustalonej lokalizacji (6 rekordów `unresolved`):** Bez powiatu i miejscowości nie można przypisać lokalnych jednostek PSP ani mediów powiatowych.

## 4. Uwagi o powiązaniu ze spółkami giełdowymi — lista do decyzji użytkownika

Żaden wiersz nie został usunięty z bazy. Poniższe obiekty wymagają decyzji, czy utrzymać je w monitoringu OSIRIS online:

- **Spółki wycofane z GPW / niepubliczne (11 obiektów):**
  - **Qemetica (d. CIECH, ticker CIE):** `qemetica-janikowo` (dodatkowo hibernacja w 2025 r.), `qemetica-inowroclaw`, `qemetica-bydgoszcz` — wycofana z GPW w 2024 r.
  - **Indykpol:** `indykpol-olsztyn-nonlisted`, `indykpol-olsztynek-nonlisted`, `indykpol-trekusek-nonlisted` — spółka niepubliczna (Grupa Drosed/LDC od lipca 2024 r.), już oznaczona jako `excluded_not_public`.
  - **TIM / 3LP:** `tim-3lp-siechnice` — TIM wycofany z GPW 5.06.2024 (przejęcie przez grupę Würth).
  - **Pelion (PEL):** `pelion-lodz` — wykluczony z GPW 29.09.2017.
  - **Farmacol (FCL):** `farmacol-katowice` — wykluczony z GPW 20.06.2017.
  - **Morele.net (MLE):** `morele-sosnowiec` — spółka niepubliczna (portfelowa MCI Capital; ticker nieaktualny).
  - **x-kom:** `xkom-czestochowa` — spółka prywatna (rekord kontrolny).
- **Obiekty zbyte lub przypisane do niewłaściwej spółki (6 obiektów):**
  - **Alumetal (`alumetal-kety`):** nie należy do Grupy Kęty (KTY); od lipca 2023 r. własność Norsk Hydro ASA (Oslo: NHY).
  - **Tauron (`tauron-nowy-bierun`):** ZG Brzeszcze sprzedane Skarbowi Państwa 31.12.2022 (obecnie Południowy Koncern Węglowy S.A.).
  - **Boryszew (`boryszew-impexmetal-konin`):** Aluminium Konin sprzedane szwedzkiemu Gränges AB w 2020 r.
  - **P.A. NOVA:** `panova-zaczernie` (sprzedane POETON Polska w czerwcu 2026 r.), `panova-klodzko-1` (sprzedane w maju 2024 r.).
  - **Echo Investment (`echo-libero-katowice`):** Libero Katowice sprzedane Summus Capital 29.10.2025.
- **Obiekty nieaktywne / zastąpione / kontrolne (4 obiekty):**
  - `dino-piotrkow` (wynajmowany magazyn zastąpiony CD Wolbórz w 2019 r.), `mirbud-marywilska44` (hala spłonęła 12.05.2024 — status odbudowy), `mobruk-walbrzych` (przeniesienie działalności po wyroku NSA z marca 2025 r.), `serinus` (rekord kontrolny bez aktywów w Polsce).

## 5. Podsumowanie zmian audytowych

1. **Scalanie duplikatów źródeł (26 grup):** Scalono 16 dokładnych duplikatów URL po normalizacji, 1 duplikat po przekierowaniu (`straz-janowlub.pl` → KP PSP Janów Lubelski) oraz 9 par podstron tych samych spółek (IR vs strona główna). Nadano stabilne `source_id` bez prefiksów `a-`/`b-` i zapisano mapowanie w `source_id_crosswalk.csv`. Usunięto parametry śledzące (`?fbclid=`, `?s=09`).
2. **Naprawa profili społecznościowych i przekierowań `gov.pl`:**
   - `a-psp-km-legnica-fb` (`facebook.com/kwpspwewroclawiu`) oraz `a-psp-km-walbrzych-x` (`twitter.com/kwpspwroclaw`) przeklasyfikowano na wojewódzkie profile KW PSP we Wrocławiu (`psp-kw-wroclaw-fb`, `psp-kw-wroclaw-x`) i przypisano do wszystkich obiektów dolnośląskich; jednocześnie dodano właściwe profile lokalne pobrane z `gov.pl`: `psp-km-legnica-fb` i `psp-km-walbrzych-x`.
   - Naprawiono ucięty URL `b-fb-psp-kp-bilgoraj` → `https://www.facebook.com/profile.php?id=100064288765165`.
   - Wykryto 4 martwe przekierowania na stronę główną `gov.pl`: naprawiono `psp-kp-warszawa-zachod` (`gov.pl/web/kppsp-warszawski-zachodni`, HTTP 200) oraz `wczk-dolnoslaskie` (`gov.pl/web/dolnoslaski-uw/oddzial-wojewodzkie-centrum-zarzadzania-kryzysowego`, HTTP 200); dla `wczk-slaskie` i `wczk-malopolskie` wpisano właściwe domeny urzędów wojewódzkich i oznaczono jako niezweryfikowane HTTP (`ERROR`, `monitoring_feasibility = low`).
3. **Frazy wyszukiwania:** Poprawiono 4 błędy przyimkowe (`w Włocławku` → `we Włocławku` w 3 rekordach, `w Wronkach` → `we Wronkach` w 1 rekordzie) oraz ujednolicono `street_fire` → `street_district_fire`.
4. **Lokalizacje (duplikaty współrzędnych i spot-check 20 obiektów):**
   - Rozstrzygnięto parę `allegro-piotrkow-hub` / `dino-piotrkow` (ul. Logistyczna 18 to park REINO IO Piotrków z hubem Allegro — zastąpiono agregator `exa.ai` oficjalnym portalem `piotrkow.pl` HTTP 200; Dino wynajmowało ten adres historycznie do 2019 r. — pozostawiono `to_verify`).
   - Potwierdzono wspólny kampus `modivo-nowy-kisielin-k2/k3` (ul. Nowy Kisielin-Naukowa 15, `site_area_approx`) oraz wspólne kompleksy przemysłowe KGHM Rudna, KGHM Lubin i Arctic Paper Kostrzyn.
   - Sprawdzono 20 losowych/kluczowych lokalizacji (w tym `kghm-cedynia`, `mondi-swiecie`, `jsw-borynia`, `modivo-nowy-kisielin-k1`): 18/20 źródeł zwróciło HTTP 200, a 2 niedziałające/agregatorowe (`allegro-piotrkow-hub`, `wielton-wielun-z2`) zastąpiono zweryfikowanymi oficjalnymi stronami (HTTP 200).
   - Uzupełniono przypisania: źródła ogólnopolskie, które jedna z części przypisała tylko swoim obiektom (GPW, Bankier ESPI, TVN24, RMF24, profile społecznościowe RCB, KG PSP, Remizy i Strażackiego), przypisano do wszystkich odpowiednich obiektów. To samo zrobiono z parami źródeł firmowych Enei, Tauronu i Cognoru. Dodano 1 338 przypisań, bez zmiany listy źródeł.
