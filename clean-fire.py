import pandas as pd

events = pd.read_csv("data/fire-events.csv")
assets = pd.read_csv("data/fire-assets.csv")

print(events.info())
print(assets.info())

df = events.merge(
    assets.drop(columns=["latitude", "longitude"]),
    "left",
    on="asset_id",
    suffixes=("_event", "_asset"),
)

print(df)

df["event_start_utc"] = pd.to_datetime(df["event_start_utc"], utc=True)
df["first_disclosure_utc"] = pd.to_datetime(df["first_disclosure_utc"], utc=True)
fallback_date = pd.to_datetime(df["event_id"].str.slice(0, 10), utc=True)

df["search_start"] = df["event_start_utc"].fillna(fallback_date) - pd.Timedelta(
    hours=12
)

df["search_end"] = df["first_disclosure_utc"].fillna(df["event_start_utc"]).fillna(
    fallback_date + pd.Timedelta(hours=24)
) + pd.Timedelta(hours=24)

# Effective search radius - site footprint + GPS precision + half VIIRS pixel (188m)
df["max_dist_m"] = df["site_radius_m"] + df["loc_precision_m"] + 188

df.to_csv("data/fire-events-assets.csv", index=False)
