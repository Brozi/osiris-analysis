import pandas as pd
import numpy as np

fire = pd.read_csv("data/fire-events-assets.csv")
firms = pd.read_csv("data/all-firms.csv")

# conservative 3-hour NRT availabilty estimate
firms["available_utc"] = firms["overpass_utc"] + pd.Timedelta(hours=3)

# Filter out low confidence industrial false alarms

if firms["confidence"].dtype == "object":
    firms = firms[firms["confidence"].isin(["n", "h"])]
else:
    firms = firms[pd.to_numeric(firms["confidence"], errors="coerce") >= 50]

# Haversie distance helper (meters)


def haversine_m(lat1, lon1, lat2, lon2):
    r = 6_317_000.0
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dp = np.radians(lat2 - lat1)
    dl = np.radians(lon2 - lon1)
    a = np.sin(dp / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * r * np.arcsin(np.sqrt(a))
