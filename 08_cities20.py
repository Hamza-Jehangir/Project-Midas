"""VIIRS counts and industrial PM2.5 for the 20-city upgrade.

Writes new files. The eight-city Milestone 3 tables are not overwritten.
"""

import numpy as np
import pandas as pd

from cities20 import CITIES_20
from config import GRID_DEG, OUT, PRIMARY_RADIUS_KM

RADIUS = PRIMARY_RADIUS_KM


def haversine_km(lat, lon, lat0, lon0):
    earth = 6371.0
    lat1 = np.radians(lat)
    lat2 = np.radians(lat0)
    dlat = np.radians(lat0 - lat)
    dlon = np.radians(lon0 - lon)
    a = np.sin(dlat / 2.0) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2.0) ** 2
    return 2.0 * earth * np.arcsin(np.sqrt(np.clip(a, 0, 1)))


def fires_25km(cities):
    fires = pd.read_csv(OUT / "fires_primary.csv", parse_dates=["acq_pst"])
    start = fires["acq_pst"].min().to_period("M")
    end = fires["acq_pst"].max().to_period("M")
    # Slider runs through December 2025. Drop a stray January 2026 label from the PST shift.
    end = min(end, pd.Period("2025-12", freq="M"))
    months = pd.period_range(start, end, freq="M")
    month_index = pd.DataFrame({"year_month": months.astype(str), "year": months.year, "month": months.month})
    lat = fires["latitude"].to_numpy()
    lon = fires["longitude"].to_numpy()
    records = []
    for city in cities.itertuples(index=False):
        dist = haversine_km(lat, lon, city.lat, city.lon)
        near = fires.loc[dist <= RADIUS, ["year_month"]]
        g = near.groupby("year_month", as_index=False).size().rename(columns={"size": "fire_count"})
        g["city"] = city.city
        records.append(g)
    counts = pd.concat(records, ignore_index=True)
    full = cities[["city", "province"]].merge(month_index, how="cross")
    out = full.merge(counts, on=["city", "year_month"], how="left")
    out["fire_count"] = out["fire_count"].fillna(0).astype(int)
    out["radius_km"] = RADIUS
    out.to_csv(OUT / "fires_city_month_20.csv", index=False)

    grid = fires[(fires["acq_pst"].dt.to_period("M") >= start) & (fires["acq_pst"].dt.to_period("M") <= end)].copy()
    grid["lat_bin"] = (np.floor(grid["latitude"] / GRID_DEG) * GRID_DEG + GRID_DEG / 2).round(4)
    grid["lon_bin"] = (np.floor(grid["longitude"] / GRID_DEG) * GRID_DEG + GRID_DEG / 2).round(4)
    monthly = grid.groupby(["year_month", "lat_bin", "lon_bin"], as_index=False).size().rename(columns={"size": "fire_count"})
    monthly.to_csv(OUT / "fires_grid_month.csv", index=False)
    return out, monthly


def industry_25km(cities):
    emis = pd.read_csv(
        OUT / "emissions_located.csv",
        usecols=["source_id", "sector", "lat", "lon", "gas", "emissions_quantity", "year_month", "year", "month", "is_zero"],
    )
    emis = emis[(emis["gas"] == "pm2_5") & (~emis["is_zero"].astype(bool))]
    assets = emis.groupby("source_id", as_index=False).agg(lat=("lat", "first"), lon=("lon", "first"), sector=("sector", "first"))
    pieces = []
    for city in cities.itertuples(index=False):
        dist = haversine_km(assets["lat"].to_numpy(), assets["lon"].to_numpy(), city.lat, city.lon)
        near_ids = assets.loc[dist <= RADIUS, "source_id"]
        sub = emis[emis["source_id"].isin(near_ids)]
        g = sub.groupby(["year_month", "year", "month"], as_index=False)["emissions_quantity"].sum()
        g = g.rename(columns={"emissions_quantity": "industry_pm25_tonnes"})
        g["city"] = city.city
        pieces.append(g)
    out = pd.concat(pieces, ignore_index=True)
    out["radius_km"] = RADIUS
    out.to_csv(OUT / "industry_city_month_20.csv", index=False)
    return out


def main():
    cities = pd.DataFrame(CITIES_20)
    fires, grid = fires_25km(cities)
    industry = industry_25km(cities)
    print(f"fire city-months {len(fires):,}  grid cells {len(grid):,}  industry rows {len(industry):,}")


if __name__ == "__main__":
    main()
