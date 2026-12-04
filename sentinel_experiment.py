import os
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from requests.api import head
import xarray as xr
from dotenv import load_dotenv

from cross_reference import haversine_m

env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=env_path, override=True)

USERNAME = os.getenv("CDSE_USERNAME")
PASSWORD = os.getenv("CDSE_PASSWORD")

if not USERNAME or not PASSWORD:
    raise RuntimeError("CDSE_USERNAME or CDSE_PASSWORD missing from .env")


def get_cdse_headers() -> dict[str, str]:
    resp = requests.post(
        "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token",
        data={
            "client_id": "cdse-public",
            "username": USERNAME,
            "password": PASSWORD,
            "grant_type": "password",
        },
        timeout=30,
    )
    token_resp = resp.json()
    if "access_token" not in token_resp:
        raise RuntimeError(f"CDSE auth failed ({resp.status_code}): {token_resp}")
    return {"Authorization": f"Bearer {token_resp['access_token']}"}


fire = pd.read_csv("data/fire-events-assets.csv")

fire["search_start"] = pd.to_datetime(fire["search_start"], utc=True)
fire["search_end"] = pd.to_datetime(fire["search_end"], utc=True)

headers = get_cdse_headers()
out_dir = Path("data/s3_frp")
out_dir.mkdir(parents=True, exist_ok=True)
ODATA_URL = "https://catalogue.dataspace.copernicus.eu/odata/v1/Products"

matches: list[pd.DataFrame] = []

for _, event in fire.iterrows():
    # only query fro search_start onward
    t0 = event["search_start"].strftime("%Y-%m-%dT%H:%M:%S.000Z")
    t1 = (event["search_end"] + pd.Timedelta(hours=6)).strftime(
        "%Y-%m-%dT%H:%M:%S.000Z"
    )
    lat, lon = event["latitude"], event["longitude"]

    frp_filter = (
        "Collection/Name eq 'SENTINEL-3' "
        "and Attributes/OData.CSC.StringAttribute/any(att:att/Name eq 'productType' and att/Value eq 'SL_2_FRP___') "
        f"and OData.CSC.Intersects(area=geography'SRID=4326;POINT({lon} {lat})') "
        f"and ContentDate/End gt {t0} and ContentDate/Start lt {t1}"
    )

    resp = requests.get(
        ODATA_URL, params={"$filter": frp_filter, "$top": 50}, timeout=30
    )
    resp.raise_for_status()
    products = resp.json().get("value", [])

    if not products:
        continue

    print(f"{event['event_id']}: checking {len(products)} post-ignition granules...")

    for prod in products:
        product_id, name = prod["Id"], prod["Name"]
        zip_path = out_dir / f"{name}.zip"

        if not zip_path.exists() or not zipfile.is_zipfile(zip_path):
            zip_path.unlink(missing_ok=True)
            download_url = f"https://download.dataspace.copernicus.eu/odata/v1/Products({product_id})/$value"
            r = requests.get(download_url, headers=headers, stream=True, timeout=120)
            if r.status_code == 401:
                headers = get_cdse_headers()
                r = requests.get(
                    download_url, headers=headers, stream=True, timeout=120
                )
            r.raise_for_status()
            tmp_path = zip_path.with_suffix(".tmp")
            with open(tmp_path, "wb") as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)

            if not zipfile.is_zipfile(tmp_path):
                preview = tmp_path.read_text(errors="replace")[:300]
                tmp_path.unlink(missing_ok=True)
                raise RuntimeError(f"CDSE did not return zip for {name}: {preview}")

            tmp_path.replace(zip_path)

        with zipfile.ZipFile(zip_path, "r") as z:
            frp_files = [m for m in z.namelist() if m.endswith("FRP_in.nc")]
            if not frp_files:
                continue
            nc_path = z.extract(frp_files[0], path=out_dir / "extracted")

        with xr.open_dataset(nc_path, decode_times=False) as ds:
            if ds.sizes.get("fires", 0) == 0:
                continue
            keep_cols = [
                c
                for c in [
                    "latitude",
                    "longitude",
                    "FRP_MWIR",
                    "FRP_SWIR",
                    "confidence",
                    "classification",
                ]
                if c in ds.variables
            ]
            df = ds[keep_cols].to_dataframe().reset_index(drop=True)
            df["dist_m"] = haversine_m(lat, lon, df["latitude"], df["longitude"])
            near = df[df["dist_m"] <= 3000].copy()
            if not near.empty:
                near["event_id"] = event["event_id"]
                near["overpass_utc"] = prod["ContentDate"]["Start"]
                near["satellite"] = name[:3]  # S3A or S3B
                near["granule_name"] = name
                matches.append(near)

if matches:
    result = pd.concat(matches, ignore_index=True).sort_values(
        ["event_id", "overpass_utc", "dist_m"]
    )
    result.to_csv("data/s3-frp-hits.csv", index=False)
    print("\n=== SENTINEL-3 SLSTR HOTSPOTS WITHIN 3 KM ===")
    print(
        result[
            [
                "event_id",
                "satellite",
                "overpass_utc",
                "dist_m",
                "FRP_MWIR",
                "FRP_SWIR",
                "confidence",
            ]
        ].to_string(index=False)
    )
else:
    print("\nNo Sentinel-3 SLSTR hotspots found within 3 km of any event.")
