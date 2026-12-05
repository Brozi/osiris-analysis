# Osiris Analysis

## Data description

[data/fire-assets.csv](data/fire-assets.csv) - List of company assets where a fire has happened before.  
[data/fire-events.csv](data/fire-events.csv) - Data regarding past fires (date, time etc).  
[data/public-company-large-assets.csv](data/public-company-large-assets.csv) - List of companies to watch for fires

## Accuracy experiments

Description of experiments conducted on additional satellite data
to try to increase the accuracy.

### Sentinel-3 SLSTR

[sentinel_experiment.py](sentinel_experiment.py) - Download Sentinel-3 SLSTR FRP data
for the fire events in [data/fire-events.csv](data/fire-events.csv).
This satellite gave 0% recall - none of the data matched the fire events

### Sentinel-2 MSI / Landsat 8/9

[sentinel2_experiment.py](sentinel2_experiment.py) - Download Sentinel-2 MSI and
Landsat 8/9 FRP data This experiment proved that we're targeting the right
coordinates (as can be
seen in the pictures), however no records were made during the fires, so this
satellite is not useful for detecting fires in the "live" approach.
