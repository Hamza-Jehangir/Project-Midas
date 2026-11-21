"""Data bundle for the single dashboard in Implementation/dashboard.

Writes plain script files (window.* globals) so the page also opens without a server.
"""

import json

import numpy as np
import pandas as pd

from config import OUT, ROOT

DASH = ROOT / "dashboard" / "data"


def write_js(name, var, payload):
    text = payload if isinstance(payload, str) else json.dumps(payload, separators=(",", ":"))
    (DASH / name).write_text(f"window.{var}={text};", encoding="utf-8")
    print(name, (DASH / name).stat().st_size)


def fire_grid(fires):
    grid = pd.read_csv(OUT / "fires_grid_month.csv")
    cities = pd.read_csv(OUT / "cities20.csv")
    grid_out = {}
    for month, part in grid.groupby("year_month"):
        grid_out[month] = part[["lon_bin", "lat_bin", "fire_count"]].to_numpy().round(3).tolist()
    return {
        "months": sorted(fires["year_month"].unique()),
        "grid": grid_out,
        "cities": cities[["city", "lat", "lon"]].to_dict("records"),
    }


def city_series(fires):
    roads = pd.read_csv(OUT / "roads_city_month.csv")
    industry = pd.read_csv(OUT / "industry_city_month_20.csv")
    cities = pd.read_csv(OUT / "cities20.csv")
    series = fires.merge(industry[["city", "year_month", "industry_pm25_tonnes"]], on=["city", "year_month"], how="left")
    series = series.merge(
        roads[["city", "year_month", "vehicle_km", "nox", "pm2_5", "bc", "road_shared", "confidence"]],
        on=["city", "year_month"],
        how="left",
    )
    payload = []
    for city, part in series.groupby("city"):
        part = part.sort_values("year_month")
        meta = cities[cities["city"] == city].iloc[0]
        payload.append(
            {
                "city": city,
                "lat": float(meta["lat"]),
                "lon": float(meta["lon"]),
                "province": meta["province"],
                "population_2023": None if pd.isna(meta["population_2023"]) else int(meta["population_2023"]),
                "road_name": None if pd.isna(meta["road_name"]) else meta["road_name"],
                "months": part["year_month"].tolist(),
                "fires": part["fire_count"].fillna(0).astype(int).tolist(),
                "industry": [None if pd.isna(v) else round(float(v), 2) for v in part["industry_pm25_tonnes"]],
                "vehicle_km": [None if pd.isna(v) else round(float(v), 1) for v in part["vehicle_km"]],
                "road_nox": [None if pd.isna(v) else round(float(v), 3) for v in part["nox"]],
                "road_shared": bool(part["road_shared"].eq(True).any()),
            }
        )
    return payload


def model_results():
    return {
        "scores": pd.read_csv(OUT / "ml_scores.csv").to_dict("records"),
        "shap_overall": pd.read_csv(OUT / "ml_shap_overall.csv").to_dict("records"),
        "shap_by_city": pd.read_csv(OUT / "ml_shap_by_city.csv").to_dict("records"),
        "clusters": pd.read_csv(OUT / "ml_clusters.csv").replace({np.nan: None}).to_dict("records"),
        "notes": [
            "The model predicts VIIRS fire detections, not PM2.5 concentration and not deaths.",
            "On 2024–2025 the gradient-boosted model does not beat the seasonal naive.",
            "SHAP values are associations. Fire history includes the same month a year earlier, so it carries the seasonal cycle.",
            "Sheikhupura has no Climate TRACE road urban area and is not clustered.",
            "Rawalpindi and Islamabad share one road urban area.",
            "Road confidence in the source file is very low or low.",
        ],
    }


def industrial_assets():
    emis = pd.read_csv(
        OUT / "emissions_located.csv",
        usecols=["source_id", "source_name", "sector", "subsector", "lat", "lon", "gas", "emissions_quantity", "is_zero"],
    )
    emis = emis[(emis["gas"] == "pm2_5") & (~emis["is_zero"].astype(bool))]
    assets = emis.groupby("source_id", as_index=False).agg(
        name=("source_name", "first"),
        sector=("sector", "first"),
        subsector=("subsector", "first"),
        lat=("lat", "first"),
        lon=("lon", "first"),
        tonnes=("emissions_quantity", "sum"),
    )
    # Agriculture rows are area sources spread across districts; the map shows point-like sectors.
    assets = assets[assets["sector"].isin(["manufacturing", "power", "fossil-fuel-operations"])]
    assets = assets[assets["tonnes"] > 0].sort_values("tonnes", ascending=False)
    return [
        {
            "name": r.name,
            "sector": r.sector,
            "subsector": r.subsector,
            "lat": round(float(r.lat), 4),
            "lon": round(float(r.lon), 4),
            "tonnes": round(float(r.tonnes), 1),
        }
        for r in assets.itertuples(index=False)
    ]


def gbd_trend():
    ihme = pd.read_csv(OUT / "ihme_clean.csv")
    sub = ihme[(ihme["measure"] == "Deaths") & (ihme["metric"] == "Rate")]
    sub = sub[sub["rei"].isin(["Ambient particulate matter pollution", "Household air pollution from solid fuels"])]
    summed = sub.groupby(["location", "rei", "year"], as_index=False)["val"].sum()
    rows = []
    for r in summed.itertuples(index=False):
        rows.append(
            {
                "province": r.location,
                "risk": "ambient" if r.rei.startswith("Ambient") else "household",
                "year": int(r.year),
                "rate": round(float(r.val), 2),
            }
        )
    return rows


def road_mix():
    roads = pd.read_csv(OUT / "roads_city_month.csv")
    out = {}
    for city, part in roads.groupby("city"):
        out[city] = {
            gas: round(float(part[gas].mean()), 3)
            for gas in ["pm2_5", "nox", "bc", "co"]
            if gas in part and part[gas].notna().any()
        }
    return out


def main():
    DASH.mkdir(parents=True, exist_ok=True)
    fires = pd.read_csv(OUT / "fires_city_month_20.csv")
    write_js("map.js", "MAP_DATA", fire_grid(fires))
    write_js("cities.js", "CITY_DATA", city_series(fires))
    write_js("model.js", "MODEL_DATA", model_results())
    write_js("pakistan.js", "PAKISTAN", (DASH / "pakistan.geojson").read_text(encoding="utf-8"))
    write_js("provinces.js", "PROVINCES", (DASH / "provinces.geojson").read_text(encoding="utf-8"))

    sectors = pd.read_csv(OUT / "sector_totals_50km_unique.csv")
    gbd = pd.read_csv(OUT / "gbd_2023_rates.csv")
    extra = {
        "assets": industrial_assets(),
        "gbd_trend": gbd_trend(),
        "gbd_2023": [
            {"province": r.location, "risk": "ambient" if r.rei.startswith("Ambient") else "household", "rate": round(float(r.val), 2)}
            for r in gbd.itertuples(index=False)
        ],
        "sectors": [{"sector": r.sector.replace("-", " "), "tonnes": round(float(r.emissions_tonnes), 1)} for r in sectors.itertuples(index=False)],
        "road_mix": road_mix(),
    }
    write_js("extra.js", "EXTRA", extra)
    print("assets", len(extra["assets"]))


if __name__ == "__main__":
    main()
