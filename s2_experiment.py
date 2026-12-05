from datetime import datetime
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import planetary_computer
import pystac_client
import rasterio
from pyproj import Transformer
from rasterio.enums import Resampling
from rasterio.windows import from_bounds


def read_window(
    href: str,
    lon: float,
    lat: float,
    half_size_m: float,
    out_shape: tuple[int, int] | None = None,
) -> np.ndarray:
    with rasterio.open(href) as src:
        transformer = Transformer.from_crs("EPSG:4326", src.crs, always_xy=True)
        cx, cy = transformer.transform(lon, lat)
        win = from_bounds(
            cx - half_size_m,
            cy - half_size_m,
            cx + half_size_m,
            cy + half_size_m,
            src.transform,
        )
        data = src.read(
            1,
            window=win,
            out_shape=out_shape,
            resampling=Resampling.bilinear,
            boundless=True,
            fill_value=0,
        )
        return data.astype(np.float32)


def normalize_rgb(
    r: np.ndarray, g: np.ndarray, b: np.ndarray, vmax: float = 3500.0
) -> np.ndarray:
    rgb = np.stack([r, g, b], axis=-1)
    return np.clip(rgb / vmax, 0.0, 1.0)


def save_comparison_figure(
    event_id: str,
    lon: float,
    lat: float,
    half_size_m: float,
    pre_item: Any,
    post_item: Any,
    out_path: Path,
) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(11, 10), dpi=150)
    panels = [
        (pre_item, "PRE-FIRE", 0),
        (post_item, "POST-FIRE", 1),
    ]

    for item, label, col_idx in panels:
        dt_str = item.datetime.strftime("%Y-%m-%d %H:%M UTC")

        # 10 m True Color (B04, B03, B02)
        b04 = read_window(item.assets["B04"].href, lon, lat, half_size_m)
        b03 = read_window(
            item.assets["B03"].href, lon, lat, half_size_m, out_shape=b04.shape
        )
        b02 = read_window(
            item.assets["B02"].href, lon, lat, half_size_m, out_shape=b04.shape
        )
        rgb = normalize_rgb(b04, b03, b02, vmax=3500.0)

        ax_rgb = axes[0, col_idx]
        ax_rgb.imshow(
            rgb, extent=[-half_size_m, half_size_m, -half_size_m, half_size_m]
        )
        ax_rgb.plot(0, 0, marker="+", color="cyan", markersize=12, markeredgewidth=1.5)
        ax_rgb.set_title(
            f"{label} True Color (10 m)\n{dt_str}", fontsize=10, fontweight="bold"
        )
        ax_rgb.set_xlabel("Meters East/West")
        ax_rgb.set_ylabel("Meters North/South")

        # 20 m False-Color SWIR Composite (B12 SWIR2, B8A NIR, B04 Red)
        b12 = read_window(item.assets["B12"].href, lon, lat, half_size_m)
        b8a = read_window(
            item.assets["B8A"].href, lon, lat, half_size_m, out_shape=b12.shape
        )
        b04_20 = read_window(
            item.assets["B04"].href, lon, lat, half_size_m, out_shape=b12.shape
        )
        swir_comp = normalize_rgb(b12, b8a, b04_20, vmax=4500.0)

        ax_swir = axes[1, col_idx]
        ax_swir.imshow(
            swir_comp, extent=[-half_size_m, half_size_m, -half_size_m, half_size_m]
        )
        ax_swir.plot(
            0, 0, marker="+", color="yellow", markersize=12, markeredgewidth=1.5
        )
        ax_swir.set_title(
            f"{label} False-Color SWIR (B12/B8A/B04)\nMax B12: {np.nanmax(b12):.0f}",
            fontsize=10,
            fontweight="bold",
        )
        ax_swir.set_xlabel("Meters East/West")
        ax_swir.set_ylabel("Meters North/South")

    fig.suptitle(f"{event_id} ({lat:.5f}, {lon:.5f})", fontsize=12, fontweight="bold")
    plt.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def main() -> None:
    fire = pd.read_csv("data/fire-events-assets.csv")
    for col in ["event_start_utc", "first_disclosure_utc", "search_start"]:
        if col in fire.columns:
            fire[col] = pd.to_datetime(fire[col], utc=True)

    fire["ref_utc"] = fire["event_start_utc"].fillna(fire["search_start"])
    if "first_disclosure_utc" in fire.columns:
        fire["ref_utc"] = fire["ref_utc"].fillna(fire["first_disclosure_utc"])

    out_dir = Path("out/s2_cutouts")
    out_dir.mkdir(parents=True, exist_ok=True)

    catalog = pystac_client.Client.open(
        "https://planetarycomputer.microsoft.com/api/stac/v1",
        modifier=planetary_computer.sign_inplace,
    )

    records: list[dict[str, Any]] = []

    for _, ev in fire.iterrows():
        event_id = str(ev["event_id"])
        lat = float(ev["latitude"])
        lon = float(ev["longitude"])
        if pd.isna(ev["ref_utc"]):
            print(f"Skipping {event_id}: no valid timestamp")
            continue
        t_fire: datetime = ev["ref_utc"].to_pydatetime()

        # Widen cutout for sprawling multi-building complexes (e.g., CTPark Bucharest West)
        site_rad = (
            float(ev["site_radius_m"])
            if "site_radius_m" in fire.columns and pd.notna(ev["site_radius_m"])
            else 600.0
        )
        half_size_m = max(1000.0, site_rad + 600.0)
        if "bucharest" in event_id.lower():
            half_size_m = max(half_size_m, 2200.0)

        t0 = (ev["ref_utc"] - pd.Timedelta(days=21)).strftime("%Y-%m-%dT%H:%M:%SZ")
        t1 = (ev["ref_utc"] + pd.Timedelta(days=21)).strftime("%Y-%m-%dT%H:%M:%SZ")
        bbox = [lon - 0.03, lat - 0.03, lon + 0.03, lat + 0.03]

        print(
            f"\n=== {event_id} (ref: {t_fire.strftime('%Y-%m-%d %H:%M UTC')}, box: +/-{half_size_m:.0f} m) ==="
        )

        # Query Sentinel-2 and Landsat separately (different STAC backends)
        all_items: list[Any] = []
        for col in ["sentinel-2-l2a", "landsat-c2-l2"]:
            search = catalog.search(
                collections=[col],
                bbox=bbox,
                datetime=f"{t0}/{t1}",
                query={"eo:cloud_cover": {"lt": 65}},
            )
            all_items.extend([it for it in search.items() if it.datetime is not None])

        all_items.sort(key=lambda x: x.datetime)

        s2_clear_pre: list[tuple[datetime, Any, float]] = []
        s2_clear_post: list[tuple[datetime, Any, float]] = []

        for item in all_items:
            dt: datetime = item.datetime
            delta_hours = (dt - t_fire).total_seconds() / 3600.0
            phase = "PRE" if delta_hours < 0 else "POST"

            if item.collection_id == "sentinel-2-l2a":
                b12 = read_window(item.assets["B12"].href, lon, lat, half_size_m)
                scl = read_window(
                    item.assets["SCL"].href, lon, lat, half_size_m, out_shape=b12.shape
                )
                valid = scl > 0
                if valid.sum() == 0:
                    continue
                # SCL classes 3 (cloud shadow), 8, 9 (clouds), 10 (cirrus)
                cloudy = np.isin(scl, [3, 8, 9, 10]) & valid
                local_cloud_pct = float(cloudy.sum() / valid.sum() * 100.0)
                if local_cloud_pct > 30.0:
                    continue

                max_swir = float(np.nanmax(b12))
                p95_swir = float(np.nanpercentile(b12, 95))
                mean_swir = float(np.nanmean(b12))
                temp_k = np.nan

                if delta_hours < 0:
                    s2_clear_pre.append((dt, item, max_swir))
                else:
                    s2_clear_post.append((dt, item, max_swir))
            else:
                # Landsat Collection 2 Level-2
                swir = read_window(item.assets["swir22"].href, lon, lat, half_size_m)
                qa = read_window(
                    item.assets["qa_pixel"].href,
                    lon,
                    lat,
                    half_size_m,
                    out_shape=swir.shape,
                ).astype(np.uint16)
                valid = (qa & 1) == 0
                if valid.sum() == 0:
                    continue
                # Bit 1: Dilated Cloud, Bit 3: Cloud, Bit 4: Cloud Shadow
                cloudy = ((qa & ((1 << 1) | (1 << 3) | (1 << 4))) != 0) & valid
                local_cloud_pct = float(cloudy.sum() / valid.sum() * 100.0)
                if local_cloud_pct > 30.0:
                    continue

                max_swir = float(np.nanmax(swir))
                p95_swir = float(np.nanpercentile(swir, 95))
                mean_swir = float(np.nanmean(swir))

                if "lwir11" in item.assets:
                    lwir = read_window(
                        item.assets["lwir11"].href, lon, lat, half_size_m
                    )
                    lwir_k = lwir * 0.00341802 + 149.0
                    temp_k = float(np.nanmax(lwir_k))
                else:
                    temp_k = np.nan

            records.append(
                {
                    "event_id": event_id,
                    "phase": phase,
                    "delta_hours": round(delta_hours, 2),
                    "overpass_utc": dt.strftime("%Y-%m-%d %H:%M:%S"),
                    "sensor": item.collection_id,
                    "local_cloud_pct": round(local_cloud_pct, 1),
                    "max_swir": round(max_swir, 1),
                    "p95_swir": round(p95_swir, 1),
                    "mean_swir": round(mean_swir, 1),
                    "max_surface_temp_k": (
                        round(temp_k, 2) if pd.notna(temp_k) else np.nan
                    ),
                }
            )
            print(
                f"  {phase:4s} ({delta_hours:+7.1f}h) | {dt.strftime('%Y-%m-%d %H:%M')} | "
                f"{item.collection_id:14s} | local_cloud={local_cloud_pct:4.1f}% | "
                f"max_swir={max_swir:7.1f}"
            )

        # Render side-by-side PNG using closest clear pre-fire and closest clear post-fire Sentinel-2 images
        if s2_clear_pre and s2_clear_post:
            best_pre = max(s2_clear_pre, key=lambda x: x[0])[1]
            best_post = min(s2_clear_post, key=lambda x: x[0])[1]
            png_path = out_dir / f"{event_id}.png"
            save_comparison_figure(
                event_id, lon, lat, half_size_m, best_pre, best_post, png_path
            )
            print(f"  -> Saved visual cutout: {png_path}")
        else:
            print(
                "  -> Skipped PNG (missing clear pre- or post-fire Sentinel-2 pass within +/-21 days)"
            )

    if records:
        df_out = pd.DataFrame(records)
        df_out.to_csv("data/s2-landsat-swir-summary.csv", index=False)
        print(
            f"\nSaved {len(df_out)} clear-sky observations to data/s2-landsat-swir-summary.csv"
        )


if __name__ == "__main__":
    main()
