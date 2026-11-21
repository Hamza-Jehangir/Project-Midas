"""Climate TRACE road-transport urban areas, joined to the 20 cities by name.

Coordinates are empty for most rows, so radii are not used. Rawalpindi and
Islamabad share one functional urban area; both receive that area's totals
and are flagged so the series is not treated as two independent traffic counts.
"""

import pandas as pd

from cities20 import CITIES_20, POPULATION_SOURCE, ROAD_DIR, SHARED_ROAD
from config import OUT

GASES = {
    "pm2_5": "emissions_pm2_5_v5_12_0.csv",
    "nox": "emissions_nox_v5_12_0.csv",
    "bc": "emissions_bc_v5_12_0.csv",
    "co": "emissions_co_v5_12_0.csv",
}

COLS = [
    "source_name",
    "start_time",
    "emissions_quantity",
    "activity",
    "emissions_quantity_confidence",
    "lat",
    "lon",
]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cities = pd.DataFrame(CITIES_20)
    cities.to_csv(OUT / "cities20.csv", index=False)

    frames = []
    for gas, filename in GASES.items():
        part = pd.read_csv(ROAD_DIR / filename, usecols=COLS)
        part["gas"] = gas
        frames.append(part)
    raw = pd.concat(frames, ignore_index=True)
    raw["start_time"] = pd.to_datetime(raw["start_time"])
    raw["year_month"] = raw["start_time"].dt.to_period("M").astype(str)
    raw["year"] = raw["start_time"].dt.year
    raw["month"] = raw["start_time"].dt.month

    wanted = {c["road_name"] for c in CITIES_20 if c["road_name"]}
    present = set(raw["source_name"].unique())
    missing = sorted(name for name in wanted if name not in present)
    unmatched_cities = [c["city"] for c in CITIES_20 if c["road_name"] is None or c["road_name"] not in present]
    pd.DataFrame({"unmatched_city": unmatched_cities, "reason": "no Climate TRACE urban area with this name"}).to_csv(
        OUT / "roads_unmatched.csv", index=False
    )

    sub = raw[raw["source_name"].isin(wanted)].copy()
    tonnes = sub.pivot_table(
        index=["source_name", "year_month", "year", "month"],
        columns="gas",
        values="emissions_quantity",
        aggfunc="sum",
    ).reset_index()
    activity = (
        sub[sub["gas"] == "pm2_5"]
        .groupby(["source_name", "year_month"], as_index=False)
        .agg(
            vehicle_km=("activity", "sum"),
            confidence=("emissions_quantity_confidence", "first"),
            lat_nonnull=("lat", lambda s: int(s.notna().sum())),
        )
    )
    monthly = tonnes.merge(activity, on=["source_name", "year_month"], how="left")

    name_to_cities = {}
    for city in CITIES_20:
        if city["road_name"]:
            name_to_cities.setdefault(city["road_name"], []).append(city["city"])
    rows = []
    for record in monthly.to_dict("records"):
        for city_name in name_to_cities.get(record["source_name"], []):
            row = dict(record)
            row["city"] = city_name
            row["road_shared"] = record["source_name"] == SHARED_ROAD
            rows.append(row)
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "roads_city_month.csv", index=False)

    note = pd.DataFrame(
        [
            {
                "source": "Climate TRACE road transportation v5.12.0",
                "rows_in": len(raw),
                "urban_areas": raw["source_name"].nunique(),
                "matched_areas": monthly["source_name"].nunique(),
                "unmatched_cities": "; ".join(unmatched_cities) if unmatched_cities else "",
                "missing_names": "; ".join(missing),
                "population_source": POPULATION_SOURCE,
                "note": "PM10 file was not in the download. Confidence is very low or low. Rawalpindi and Islamabad share one urban area.",
            }
        ]
    )
    note.to_csv(OUT / "roads_provenance.csv", index=False)
    print(note.to_string(index=False))
    print("city-months", len(out))


if __name__ == "__main__":
    main()
