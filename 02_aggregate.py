"""Step 4 representations: city radii and a common 0.25 degree grid.

Radii are declared proxies for a point, an administrative city, and a wider urban area.
They are not official boundaries.
"""

import numpy as np
import pandas as pd

from config import CITIES, GRID_DEG, OUT, RADII_KM


def haversine_km(lat, lon, lat0, lon0):
    radius = 6371.0
    lat1 = np.radians(lat)
    lat2 = np.radians(lat0)
    dlat = np.radians(lat0 - lat)
    dlon = np.radians(lon0 - lon)
    a = np.sin(dlat / 2.0) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2.0) ** 2
    return 2.0 * radius * np.arcsin(np.sqrt(np.clip(a, 0, 1)))


def city_frame():
    return pd.DataFrame(CITIES)


def aggregate_fires_clean(cities):
    """Count primary and low-confidence fires separately, then align to a full month grid."""
    fires = pd.read_csv(OUT / "fires_primary.csv", parse_dates=["acq_pst"])
    low = pd.read_csv(OUT / "fires_low_confidence.csv", parse_dates=["acq_pst"])
    start = min(fires["acq_pst"].min(), low["acq_pst"].min()).to_period("M")
    end = max(fires["acq_pst"].max(), low["acq_pst"].max()).to_period("M")
    # The study period ends in December 2025. The UTC to PST shift can push a few
    # late 31 December detections into January 2026; that partial month is dropped.
    end = min(end, pd.Period("2025-12", freq="M"))
    months = pd.period_range(start, end, freq="M")
    month_index = pd.DataFrame({"year_month": months.astype(str), "year": months.year, "month": months.month})

    def counts(frame, value_name):
        records = []
        lat = frame["latitude"].to_numpy()
        lon = frame["longitude"].to_numpy()
        for city in cities.itertuples(index=False):
            dist = haversine_km(lat, lon, city.lat, city.lon)
            mask = dist <= max(RADII_KM)
            near = frame.loc[mask, ["year_month", "frp", "daynight"]].copy()
            near_dist = dist[mask]
            for radius in RADII_KM:
                sub = near.loc[near_dist <= radius]
                if sub.empty:
                    g = pd.DataFrame(columns=["year_month", value_name, f"{value_name}_frp", f"{value_name}_night"])
                else:
                    g = sub.groupby("year_month", as_index=False).agg(
                        **{
                            value_name: ("frp", "size"),
                            f"{value_name}_frp": ("frp", "sum"),
                            f"{value_name}_night": ("daynight", lambda s: int((s == "N").sum())),
                        }
                    )
                g["city"] = city.city
                g["radius_km"] = radius
                records.append(g)
        return pd.concat(records, ignore_index=True)

    primary = counts(fires, "fire_count")
    low_counts = counts(low, "low_count")
    keys = cities.assign(_k=1).merge(pd.DataFrame({"radius_km": RADII_KM, "_k": 1}), on="_k").drop(columns="_k")
    full = keys.merge(month_index, how="cross")
    out = full.merge(primary, on=["city", "radius_km", "year_month"], how="left")
    out = out.merge(low_counts, on=["city", "radius_km", "year_month"], how="left")
    for col in ["fire_count", "fire_count_frp", "fire_count_night", "low_count", "low_count_frp", "low_count_night"]:
        out[col] = out[col].fillna(0)
    out["day_count"] = (out["fire_count"] - out["fire_count_night"]).clip(lower=0)
    out.to_csv(OUT / "fires_city_month.csv", index=False)

    # Common grid over the primary detections.
    grid = fires.copy()
    grid["lat_bin"] = np.floor(grid["latitude"] / GRID_DEG) * GRID_DEG + GRID_DEG / 2
    grid["lon_bin"] = np.floor(grid["longitude"] / GRID_DEG) * GRID_DEG + GRID_DEG / 2
    grid_counts = grid.groupby(["lat_bin", "lon_bin"], as_index=False).agg(
        fire_count=("frp", "size"),
        frp_sum=("frp", "sum"),
    )
    grid_counts.to_csv(OUT / "fires_grid.csv", index=False)
    return out


def aggregate_emissions(cities):
    emis = pd.read_csv(OUT / "emissions_located.csv", parse_dates=["start_time"])
    # One distance per asset, then broadcast to asset-months.
    assets = emis.groupby("source_id", as_index=False).agg(lat=("lat", "first"), lon=("lon", "first"))
    dist_frames = []
    for city in cities.itertuples(index=False):
        dist = haversine_km(assets["lat"].to_numpy(), assets["lon"].to_numpy(), city.lat, city.lon)
        part = assets[["source_id"]].copy()
        part["city"] = city.city
        part["province"] = city.province
        part["distance_km"] = dist
        dist_frames.append(part[part["distance_km"] <= max(RADII_KM)])
    distances = pd.concat(dist_frames, ignore_index=True)
    joined = emis.merge(distances, on="source_id", how="inner")

    records = []
    for radius in RADII_KM:
        sub = joined[joined["distance_km"] <= radius]
        g = sub.groupby(
            ["city", "province", "year_month", "year", "month", "sector", "gas", "is_zero"],
            as_index=False,
        ).agg(emissions_tonnes=("emissions_quantity", "sum"), n_assets=("source_id", "nunique"))
        g["radius_km"] = radius
        records.append(g)
    out = pd.concat(records, ignore_index=True)
    out.to_csv(OUT / "emissions_city_month.csv", index=False)
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cities = city_frame()
    cities.to_csv(OUT / "cities.csv", index=False)
    fires = aggregate_fires_clean(cities)
    emis = aggregate_emissions(cities)
    print(f"fire city-months: {len(fires):,}")
    print(f"emission city-months: {len(emis):,}")


if __name__ == "__main__":
    main()
