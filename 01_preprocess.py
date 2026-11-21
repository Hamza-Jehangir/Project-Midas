"""Step 3 of the Milestone 2 pipeline: QA, units, and a provenance table.

VIIRS is the only fire source. MODIS is not read.
"""

from pathlib import Path

import pandas as pd

from config import EMISSION_PATHS, FIRE_PATH, IHME_PATH, OUT

EMISSION_COLS = [
    "source_id",
    "source_name",
    "sector",
    "subsector",
    "start_time",
    "lat",
    "lon",
    "gas",
    "emissions_quantity",
]


def _provenance_row(source, version, path, rows_in, rows_out, units, filters, role):
    return {
        "source": source,
        "version": version,
        "file": str(path),
        "rows_in": rows_in,
        "rows_out": rows_out,
        "units": units,
        "filters": filters,
        "role": role,
    }


def preprocess_fires():
    usecols = [
        "latitude",
        "longitude",
        "acq_date",
        "acq_time",
        "confidence",
        "frp",
        "daynight",
        "type",
        "version",
        "satellite",
    ]
    raw = pd.read_csv(FIRE_PATH, usecols=usecols)
    rows_in = len(raw)
    version = str(raw["version"].mode().iloc[0])
    satellite = str(raw["satellite"].mode().iloc[0])

    # acq_time is HHMM UTC. Shift to Pakistan Standard Time (UTC+5) before the month label.
    hhmm = raw["acq_time"].astype(int)
    hours = hhmm // 100
    minutes = hhmm % 100
    utc = pd.to_datetime(raw["acq_date"]) + pd.to_timedelta(hours, unit="h") + pd.to_timedelta(minutes, unit="m")
    pst = utc + pd.Timedelta(hours=5)

    clean = pd.DataFrame(
        {
            "latitude": raw["latitude"].astype(float),
            "longitude": raw["longitude"].astype(float),
            "acq_pst": pst,
            "year": pst.dt.year,
            "month": pst.dt.month,
            "year_month": pst.dt.to_period("M").astype(str),
            "confidence": raw["confidence"].astype(str).str.lower(),
            "frp": pd.to_numeric(raw["frp"], errors="coerce"),
            "daynight": raw["daynight"].astype(str),
            "type": pd.to_numeric(raw["type"], errors="coerce"),
        }
    )
    # Primary set: vegetation fires, nominal or high confidence.
    # Low-confidence rows are retained in a companion file for the ablation only.
    vegetation = clean[clean["type"] == 0].copy()
    primary = vegetation[vegetation["confidence"].isin(["n", "h"])].copy()
    low = vegetation[vegetation["confidence"] == "l"].copy()

    primary.to_csv(OUT / "fires_primary.csv", index=False)
    low.to_csv(OUT / "fires_low_confidence.csv", index=False)

    return _provenance_row(
        source=f"NASA FIRMS VIIRS active fire ({satellite})",
        version=f"collection {version}",
        path=FIRE_PATH,
        rows_in=rows_in,
        rows_out=len(primary),
        units="detection count; FRP in MW",
        filters=(
            f"type==0 (vegetation); confidence in {{n,h}}; "
            f"low-confidence vegetation rows kept aside: {len(low)}; "
            "timestamps shifted from UTC to PST (UTC+5)"
        ),
        role="Primary measurable: active-fire activity, not aerosol optical depth and not surface PM2.5",
    )


def preprocess_emissions():
    frames = []
    rows_in = 0
    for gas, path in EMISSION_PATHS.items():
        part = pd.read_csv(path, usecols=EMISSION_COLS)
        rows_in += len(part)
        part["gas"] = part["gas"].fillna(gas)
        frames.append(part)
    raw = pd.concat(frames, ignore_index=True)
    raw["emissions_quantity"] = pd.to_numeric(raw["emissions_quantity"], errors="coerce")
    raw["lat"] = pd.to_numeric(raw["lat"], errors="coerce")
    raw["lon"] = pd.to_numeric(raw["lon"], errors="coerce")
    raw["start_time"] = pd.to_datetime(raw["start_time"])

    located = raw.dropna(subset=["lat", "lon", "emissions_quantity"]).copy()
    located["year"] = located["start_time"].dt.year
    located["month"] = located["start_time"].dt.month
    located["year_month"] = located["start_time"].dt.to_period("M").astype(str)
    located["is_zero"] = located["emissions_quantity"] == 0

    # Primary rows exclude zeros. Zeros stay in the file so the ablation can add them back.
    primary = located.loc[~located["is_zero"], EMISSION_COLS[:9] + ["year", "month", "year_month"]].copy()
    # Rewrite a compact table that still flags zeros.
    keep_cols = [
        "source_id",
        "source_name",
        "sector",
        "subsector",
        "start_time",
        "lat",
        "lon",
        "gas",
        "emissions_quantity",
        "year",
        "month",
        "year_month",
        "is_zero",
    ]
    located[keep_cols].to_csv(OUT / "emissions_located.csv", index=False)

    n_sources = located["source_id"].nunique()
    return _provenance_row(
        source="Climate TRACE asset-month emissions",
        version="v5.12.0",
        path=EMISSION_PATHS["pm2_5"].parent,
        rows_in=rows_in,
        rows_out=len(primary),
        units="tonnes of pm2_5, nox, or co per asset-month",
        filters=(
            f"three gas files concatenated; rows without coordinates dropped "
            f"({int(raw[['lat','lon']].isna().any(axis=1).sum())}); "
            f"zero-quantity rows retained in emissions_located.csv for ablation only "
            f"({int(located['is_zero'].sum())}); located assets: {n_sources}"
        ),
        role="Context: modelled source activity, not measured concentration",
    )


def preprocess_ihme():
    raw = pd.read_csv(IHME_PATH)
    rows_in = len(raw)
    keep_measures = ["Deaths", "DALYs (Disability-Adjusted Life Years)"]
    keep_metrics = ["Number", "Rate"]
    keep_rei = [
        "Air pollution",
        "Ambient particulate matter pollution",
        "Household air pollution from solid fuels",
        "Ambient ozone pollution",
    ]
    clean = raw[
        raw["measure"].isin(keep_measures)
        & raw["metric"].isin(keep_metrics)
        & raw["rei"].isin(keep_rei)
    ].copy()
    clean.to_csv(OUT / "ihme_clean.csv", index=False)
    return _provenance_row(
        source="IHME Global Burden of Disease 2023 Results",
        version="GBD 2023",
        path=IHME_PATH,
        rows_in=rows_in,
        rows_out=len(clean),
        units="death or DALY counts, percents, and rates per 100,000, with upper and lower bounds",
        filters="Deaths and DALYs; Number and Rate; four air-pollution risk factors; all ages; both sexes",
        role="Provincial health outcome. Modelled estimates. Not a city measurement and not a validation of fires or emissions",
    )


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [preprocess_fires(), preprocess_emissions(), preprocess_ihme()]
    provenance = pd.DataFrame(rows)
    provenance.to_csv(OUT / "provenance.csv", index=False)
    print(provenance[["source", "rows_in", "rows_out"]].to_string(index=False))


if __name__ == "__main__":
    main()
