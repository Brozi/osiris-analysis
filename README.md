# Osiris Analysis

## Data description

[data/fire-assets.csv](data/fire-assets.csv) - List of company assets where a fire has happened before.  
[data/fire-events.csv](data/fire-events.csv) - Data regarding past fires (date, time etc).  
[data/public-company-large-assets.csv](data/public-company-large-assets.csv) - List of companies to watch for fires

## Eksperyment wieloźródłowy (gałąź `BZ`)

Konfiguracja 10 zdarzeń: [config/historical_events.yaml](config/historical_events.yaml).  
Audyt Etapu 1: [docs/historical_multisource_experiment/audit.md](docs/historical_multisource_experiment/audit.md).  
Etap 2 (tekst): [reports/historical_multisource_experiment_etap2.md](reports/historical_multisource_experiment_etap2.md).  
Etap 3 (powietrze): [reports/historical_multisource_experiment_etap3.md](reports/historical_multisource_experiment_etap3.md).  
Etap 4 (SEVIRI): [reports/historical_multisource_experiment_etap4.md](reports/historical_multisource_experiment_etap4.md).  
Etap 5 (Sentinel-3): [reports/sentinel3_observability.md](reports/sentinel3_observability.md).

**Storage danych (Cyfronet, zespół `plggziolko`):**  
`/net/pr2/projects/plgrid/plggziolko/osiris-analysis/` — surowe pliki, interim, processed, manifesty, wyniki.  
Szczegóły: [config/storage.yaml](config/storage.yaml). Duże pobrania nie trafiają do Git.
