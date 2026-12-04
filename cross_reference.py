from pathlib import Path

import numpy as np
import pandas as pd

from clean_firms import clean_firms

# Haversie distance helper (meters)


def haversine_m(lat1, lon1, lat2, lon2):
    r = 6_371_000.0
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dp = np.radians(lat2 - lat1)
    dl = np.radians(lon2 - lon1)
    a = np.sin(dp / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * r * np.arcsin(np.sqrt(a))


if __name__ == "__main__":

    all_firms_path = Path("data/all-firms.csv")

    fire = pd.read_csv("data/fire-events-assets.csv")

    for col in [
        "event_start_utc",
        "first_disclosure_utc",
        "search_start",
        "search_end",
    ]:
        if col in fire.columns:
            fire[col] = pd.to_datetime(fire[col], utc=True)

    # check whether all-firms exists. If not, generate it
    if not all_firms_path.exists():
        firms = clean_firms()
    else:
        firms = pd.read_csv("data/all-firms.csv", dtype={"version": "string"})

    firms["overpass_utc"] = pd.to_datetime(firms["overpass_utc"], utc=True)

    # conservative 3-hour NRT availabilty estimate
    firms["available_utc"] = firms["overpass_utc"] + pd.Timedelta(hours=3)

    # Filter out low confidence industrial false alarms

    confidence_text = firms["confidence"].astype(str).str.strip().str.lower()
    confidence_numeric = pd.to_numeric(firms["confidence"], errors="coerce")

    firms = firms[confidence_text.isin(["h", "n"]) | (confidence_numeric >= 50)]

    results = []

    for _, event in fire.iterrows():
        time_mask = (firms["overpass_utc"] >= event["search_start"]) & (
            firms["overpass_utc"] <= event["search_end"]
        )
        candidates = firms.loc[time_mask].copy()
        candidates["dist_m"] = haversine_m(
            event["latitude"],
            event["longitude"],
            candidates["latitude"],
            candidates["longitude"],
        )

        hits = candidates[candidates["dist_m"] <= event["max_dist_m"]].sort_values(
            "overpass_utc"
        )

        if hits.empty:
            results.append(
                {
                    "event_id": event["event_id"],
                    "company": event["company"],
                    "status": "MISSED_BY_SATELLITE",
                    "lead_time_hours": np.nan,
                }
            )
            continue
        first_hit = hits.iloc[0]
        if pd.notna(event["first_disclosure_utc"]):
            lead_hours = (
                event["first_disclosure_utc"] - first_hit["available_utc"]
            ).total_seconds() / 3600.0
            status = (
                "BEAT_DISCLOSURE" if lead_hours > 0 else "DETECTED_AFTER_DISCLOSURE"
            )

        else:
            lead_hours = np.nan
            status = "DETECTED_NO_DISCLOSURE_TIMESTAMP"

        results.append(
            {
                "event_id": event["event_id"],
                "company": event["company"],
                "status": status,
                "overpass_utc": first_hit["overpass_utc"],
                "available_utc": first_hit["available_utc"],
                "first_disclosure_utc": event["first_disclosure_utc"],
                "lead_time_hours": (
                    round(lead_hours, 2) if pd.notna(lead_hours) else np.nan
                ),
                "min_dist_m": round(hits["dist_m"].min(), 1),
                # fire radiative power (mw)
                "frp_mw": first_hit.get("frp", np.nan),
            }
        )
    summary = pd.DataFrame(results)

    summary.to_csv("out/results.csv", index=False)

    print(summary.to_string(index=False))
