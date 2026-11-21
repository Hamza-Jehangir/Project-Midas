"""Trends, rank stability, time-ordered baselines, ablations, and a small-n health correlation.

SARIMA is not used. statsmodels is not installed, and Milestone 2 already treats a
seasonal-naive forecast as the baseline a more complex model must beat.
"""

import numpy as np
import pandas as pd
from scipy import stats

from config import OUT, PRIMARY_GAS, PRIMARY_RADIUS_KM

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def mann_kendall(values):
    x = np.asarray(values, dtype=float)
    n = len(x)
    if n < 8 or np.allclose(x, x[0]):
        return np.nan, np.nan
    s = 0.0
    for k in range(n - 1):
        s += np.sign(x[k + 1 :] - x[k]).sum()
    _, counts = np.unique(x, return_counts=True)
    tie = np.sum(counts * (counts - 1) * (2 * counts + 5))
    var_s = (n * (n - 1) * (2 * n + 5) - tie) / 18.0
    if var_s <= 0:
        return float(s), 1.0
    if s > 0:
        z = (s - 1) / np.sqrt(var_s)
    elif s < 0:
        z = (s + 1) / np.sqrt(var_s)
    else:
        z = 0.0
    p = 2 * stats.norm.sf(abs(z))
    return float(s), float(p)


def trend_row(city, radius, series, label, values):
    y = np.asarray(values, dtype=float)
    t = np.arange(len(y), dtype=float)
    slope, intercept, low, high = stats.theilslopes(y, t, alpha=0.05)
    ols = np.polyfit(t, y, 1)[0]
    s, p = mann_kendall(y)
    return {
        "city": city,
        "radius_km": radius,
        "series": label,
        "n_months": len(y),
        "mean": float(np.mean(y)),
        "sen_slope_per_year": float(slope * 12),
        "sen_low_per_year": float(low * 12),
        "sen_high_per_year": float(high * 12),
        "ols_slope_per_year": float(ols * 12),
        "mk_s": s,
        "mk_p": p,
    }


def complete_series(frame, value_col, start, end):
    months = pd.period_range(start, end, freq="M")
    idx = pd.DataFrame({"year_month": months.astype(str)})
    out = idx.merge(frame[["year_month", value_col]], on="year_month", how="left")
    out[value_col] = out[value_col].fillna(0.0)
    return out[value_col].to_numpy()


def emission_totals(emis, gas, include_zero, drop_agriculture):
    sub = emis[emis["gas"] == gas].copy()
    if not include_zero:
        sub = sub[~sub["is_zero"].astype(bool)]
    if drop_agriculture:
        sub = sub[sub["sector"] != "agriculture"]
    return sub.groupby(["city", "province", "radius_km", "year_month", "year", "month"], as_index=False)[
        "emissions_tonnes"
    ].sum()


def mae_rmse(y, yhat):
    err = np.asarray(y, dtype=float) - np.asarray(yhat, dtype=float)
    return float(np.mean(np.abs(err))), float(np.sqrt(np.mean(err ** 2)))


def seasonal_naive(train, test, full):
    """Predict each test month with the value 12 months earlier on the full series."""
    # full is train+test in order. test starts at len(train).
    start = len(train)
    preds = []
    for i in range(start, start + len(test)):
        preds.append(full[i - 12] if i >= 12 else np.mean(train))
    return np.asarray(preds, dtype=float)


def ols_forecast(train, test):
    t = np.arange(len(train), dtype=float)
    slope, intercept = np.polyfit(t, train, 1)
    t_test = np.arange(len(train), len(train) + len(test), dtype=float)
    return intercept + slope * t_test


def rank_table(means, value_col, label):
    rows = []
    for radius, part in means.groupby("radius_km"):
        ordered = part.sort_values(value_col, ascending=False).reset_index(drop=True)
        ordered["rank"] = np.arange(1, len(ordered) + 1)
        ordered["ranking"] = label
        rows.append(ordered)
    return pd.concat(rows, ignore_index=True)


def concordance(ranks, value_name):
    wide = ranks.pivot(index="city", columns="radius_km", values="rank")
    radii = list(wide.columns)
    rows = []
    for i, a in enumerate(radii):
        for b in radii[i + 1 :]:
            spear = stats.spearmanr(wide[a], wide[b])
            kend = stats.kendalltau(wide[a], wide[b])
            rows.append(
                {
                    "measure": value_name,
                    "radius_a": int(a),
                    "radius_b": int(b),
                    "spearman_rho": float(spear.statistic),
                    "spearman_p": float(spear.pvalue),
                    "kendall_tau": float(kend.statistic),
                    "kendall_p": float(kend.pvalue),
                }
            )
    return pd.DataFrame(rows)


def baseline_block(series_by_city, train_end_year, label):
    rows = []
    for city, frame in series_by_city:
        frame = frame.sort_values("year_month")
        y = frame["value"].to_numpy(dtype=float)
        years = frame["year"].to_numpy()
        train_mask = years <= train_end_year
        test_mask = years > train_end_year
        if train_mask.sum() < 24 or test_mask.sum() < 6:
            continue
        train, test = y[train_mask], y[test_mask]
        full = y
        forecasts = {
            "city_mean": np.full(len(test), train.mean()),
            "seasonal_naive": seasonal_naive(train, test, full),
            "ols_trend": ols_forecast(train, test),
        }
        for name, pred in forecasts.items():
            mae, rmse = mae_rmse(test, pred)
            rows.append(
                {
                    "series": label,
                    "city": city,
                    "baseline": name,
                    "train_end_year": train_end_year,
                    "n_train": int(train_mask.sum()),
                    "n_test": int(test_mask.sum()),
                    "mae": mae,
                    "rmse": rmse,
                }
            )
    return pd.DataFrame(rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    fires = pd.read_csv(OUT / "fires_city_month.csv")
    emis = pd.read_csv(OUT / "emissions_city_month.csv")
    ihme = pd.read_csv(OUT / "ihme_clean.csv")
    cities = pd.read_csv(OUT / "cities.csv")

    fire_start = fires["year_month"].min()
    fire_end = fires["year_month"].max()
    emis_pm = emission_totals(emis, PRIMARY_GAS, include_zero=False, drop_agriculture=False)
    emis_start = emis_pm["year_month"].min()
    emis_end = emis_pm["year_month"].max()

    trend_rows = []
    for (city, radius), part in fires.groupby(["city", "radius_km"]):
        y = complete_series(part, "fire_count", fire_start, fire_end)
        trend_rows.append(trend_row(city, radius, "fires", "viirs_fire_count", y))
        y_day = complete_series(part, "day_count", fire_start, fire_end)
        trend_rows.append(trend_row(city, radius, "fires", "viirs_day_count", y_day))
        y_low = complete_series(part.assign(with_low=part["fire_count"] + part["low_count"]), "with_low", fire_start, fire_end)
        trend_rows.append(trend_row(city, radius, "fires", "viirs_fire_count_with_low", y_low))

    for (city, radius), part in emis_pm.groupby(["city", "radius_km"]):
        y = complete_series(part, "emissions_tonnes", emis_start, emis_end)
        trend_rows.append(trend_row(city, radius, "emissions", "pm25_tonnes", y))

    emis_no_ag = emission_totals(emis, PRIMARY_GAS, include_zero=False, drop_agriculture=True)
    for (city, radius), part in emis_no_ag.groupby(["city", "radius_km"]):
        if radius != PRIMARY_RADIUS_KM:
            continue
        y = complete_series(part, "emissions_tonnes", emis_start, emis_end)
        trend_rows.append(trend_row(city, radius, "emissions", "pm25_tonnes_no_agriculture", y))

    emis_with_zero = emission_totals(emis, PRIMARY_GAS, include_zero=True, drop_agriculture=False)
    for (city, radius), part in emis_with_zero.groupby(["city", "radius_km"]):
        if radius != PRIMARY_RADIUS_KM:
            continue
        y = complete_series(part, "emissions_tonnes", emis_start, emis_end)
        trend_rows.append(trend_row(city, radius, "emissions", "pm25_tonnes_with_zeros", y))

    trends = pd.DataFrame(trend_rows)
    trends.to_csv(OUT / "trends.csv", index=False)

    # Seasonality on the primary radius.
    season = (
        fires[fires["radius_km"] == PRIMARY_RADIUS_KM]
        .groupby(["city", "month"], as_index=False)["fire_count"]
        .mean()
        .rename(columns={"fire_count": "mean_fire_count"})
    )
    season["month_name"] = season["month"].map(lambda m: MONTHS[int(m) - 1])
    season.to_csv(OUT / "seasonality.csv", index=False)

    # Rankings: full-period mean monthly fire count, and 2021-2023 overlap.
    def fire_means(frame, label):
        g = frame.groupby(["city", "radius_km"], as_index=False)["fire_count"].mean()
        g = g.rename(columns={"fire_count": "mean_value"})
        g["ranking"] = label
        return g

    overlap = fires[fires["year"].between(2021, 2023)]
    means = pd.concat(
        [
            fire_means(fires, "fires_full_period"),
            fire_means(overlap, "fires_2021_2023"),
        ],
        ignore_index=True,
    )
    emis_overlap = emis_pm[emis_pm["year"].between(2021, 2023)]
    emis_means = emis_overlap.groupby(["city", "radius_km"], as_index=False)["emissions_tonnes"].mean()
    emis_means = emis_means.rename(columns={"emissions_tonnes": "mean_value"})
    emis_means["ranking"] = "pm25_2021_2023"
    means = pd.concat([means, emis_means], ignore_index=True)

    rank_rows = []
    conc_rows = []
    for label, part in means.groupby("ranking"):
        ranked = rank_table(part, "mean_value", label)
        rank_rows.append(ranked)
        conc_rows.append(concordance(ranked, label))
    ranks = pd.concat(rank_rows, ignore_index=True)
    concordance_df = pd.concat(conc_rows, ignore_index=True)
    ranks.to_csv(OUT / "ranks.csv", index=False)
    concordance_df.to_csv(OUT / "rank_concordance.csv", index=False)

    # Baselines at the primary radius.
    fire_primary = fires[fires["radius_km"] == PRIMARY_RADIUS_KM][
        ["city", "year_month", "year", "fire_count"]
    ].rename(columns={"fire_count": "value"})
    emis_primary = emis_pm[emis_pm["radius_km"] == PRIMARY_RADIUS_KM][
        ["city", "year_month", "year", "emissions_tonnes"]
    ].rename(columns={"emissions_tonnes": "value"})
    # Fill missing emission months with zero before the split.
    emis_filled = []
    for city, part in emis_primary.groupby("city"):
        months = pd.period_range(emis_start, emis_end, freq="M")
        idx = pd.DataFrame({"year_month": months.astype(str), "year": months.year, "city": city})
        merged = idx.merge(part.drop(columns="year"), on=["city", "year_month"], how="left")
        merged["value"] = merged["value"].fillna(0.0)
        emis_filled.append(merged)
    emis_primary = pd.concat(emis_filled, ignore_index=True)

    baselines = pd.concat(
        [
            baseline_block(fire_primary.groupby("city"), 2022, "viirs_fire_count_25km"),
            baseline_block(emis_primary.groupby("city"), 2023, "pm25_tonnes_25km"),
        ],
        ignore_index=True,
    )
    baselines.to_csv(OUT / "baselines.csv", index=False)

    # Ablation summary: change in rank and in Sen slope at 25 km.
    def slope_map(series_name):
        sub = trends[(trends["series"] == series_name) & (trends["radius_km"] == PRIMARY_RADIUS_KM)]
        return sub.set_index("city")["sen_slope_per_year"]

    def rank_map(frame, value_col):
        g = frame.groupby("city", as_index=False)[value_col].mean().sort_values(value_col, ascending=False)
        g["rank"] = np.arange(1, len(g) + 1)
        return g.set_index("city")["rank"]

    primary_25 = fires[fires["radius_km"] == PRIMARY_RADIUS_KM]
    day_ranks = rank_map(primary_25, "day_count")
    all_ranks = rank_map(primary_25, "fire_count")
    with_low = primary_25.assign(with_low=primary_25["fire_count"] + primary_25["low_count"])
    low_ranks = rank_map(with_low, "with_low")

    r10 = rank_map(fires[fires["radius_km"] == 10], "fire_count")
    r50 = rank_map(fires[fires["radius_km"] == 50], "fire_count")

    pm_primary_ranks = rank_map(emis_pm[emis_pm["radius_km"] == PRIMARY_RADIUS_KM], "emissions_tonnes")
    pm_no_ag_ranks = rank_map(emis_no_ag[emis_no_ag["radius_km"] == PRIMARY_RADIUS_KM], "emissions_tonnes")
    pm_zero_ranks = rank_map(emis_with_zero[emis_with_zero["radius_km"] == PRIMARY_RADIUS_KM], "emissions_tonnes")

    slope_primary = slope_map("viirs_fire_count")
    slope_day = slope_map("viirs_day_count")
    slope_low = slope_map("viirs_fire_count_with_low")
    slope_r10 = trends[(trends["series"] == "viirs_fire_count") & (trends["radius_km"] == 10)].set_index("city")[
        "sen_slope_per_year"
    ]
    slope_r50 = trends[(trends["series"] == "viirs_fire_count") & (trends["radius_km"] == 50)].set_index("city")[
        "sen_slope_per_year"
    ]
    slope_pm = slope_map("pm25_tonnes")
    slope_no_ag = slope_map("pm25_tonnes_no_agriculture")
    slope_zero = slope_map("pm25_tonnes_with_zeros")

    comparisons = [
        ("drop_low_confidence", all_ranks, low_ranks, slope_primary, slope_low),
        ("drop_night_fires", all_ranks, day_ranks, slope_primary, slope_day),
        ("radius_10_vs_50", r10, r50, slope_r10, slope_r50),
        ("drop_agriculture_pm25", pm_primary_ranks, pm_no_ag_ranks, slope_pm, slope_no_ag),
        ("include_zero_pm25", pm_primary_ranks, pm_zero_ranks, slope_pm, slope_zero),
    ]
    abl_rows = []
    for name, base_rank, alt_rank, base_slope, alt_slope in comparisons:
        cities_idx = base_rank.index.intersection(alt_rank.index)
        rank_changed = int((base_rank.loc[cities_idx] != alt_rank.loc[cities_idx]).sum())
        spear = stats.spearmanr(base_rank.loc[cities_idx], alt_rank.loc[cities_idx])
        slope_delta = (alt_slope.loc[cities_idx] - base_slope.loc[cities_idx]).abs()
        abl_rows.append(
            {
                "ablation": name,
                "cities_whose_rank_changes": rank_changed,
                "spearman_between_rankings": float(spear.statistic),
                "median_abs_slope_change": float(slope_delta.median()),
                "max_abs_slope_change": float(slope_delta.max()),
            }
        )
    ablation = pd.DataFrame(abl_rows)
    ablation.to_csv(OUT / "ablation.csv", index=False)

    # Per-city rank and slope pairs for the report.
    detail_rows = []
    for name, base_rank, alt_rank, base_slope, alt_slope in comparisons:
        for city in base_rank.index:
            detail_rows.append(
                {
                    "ablation": name,
                    "city": city,
                    "rank_primary": int(base_rank.loc[city]),
                    "rank_variant": int(alt_rank.loc[city]) if city in alt_rank.index else np.nan,
                    "slope_primary": float(base_slope.loc[city]),
                    "slope_variant": float(alt_slope.loc[city]) if city in alt_slope.index else np.nan,
                }
            )
    pd.DataFrame(detail_rows).to_csv(OUT / "ablation_detail.csv", index=False)

    # Health association, 2021-2023, primary radius. Descriptive only.
    # Cause-specific rates are added. Averaging them would understate the combined burden.
    # Summed lower/upper bounds are not a valid combined interval, so they are not used.
    gbd = ihme[
        (ihme["measure"] == "Deaths")
        & (ihme["metric"] == "Rate")
        & (ihme["rei"] == "Ambient particulate matter pollution")
        & (ihme["year"].between(2021, 2023))
    ]
    gbd_year = gbd.groupby(["location", "year"], as_index=False)["val"].sum()
    gbd_mean = gbd_year.groupby("location", as_index=False).agg(death_rate=("val", "mean"))
    fire_city = (
        overlap[overlap["radius_km"] == PRIMARY_RADIUS_KM]
        .groupby(["city", "province"], as_index=False)["fire_count"]
        .mean()
        .rename(columns={"fire_count": "mean_monthly_fires"})
    )
    pm_city = (
        emis_overlap[emis_overlap["radius_km"] == PRIMARY_RADIUS_KM]
        .groupby("city", as_index=False)["emissions_tonnes"]
        .mean()
        .rename(columns={"emissions_tonnes": "mean_monthly_pm25_tonnes"})
    )
    city_join = fire_city.merge(pm_city, on="city", how="left").merge(
        gbd_mean, left_on="province", right_on="location", how="left"
    )
    city_join.to_csv(OUT / "city_health_join.csv", index=False)

    # Province rollup: mean of city intensities, so overlapping buffers are not summed.
    prov = city_join.groupby("province", as_index=False).agg(
        mean_monthly_fires=("mean_monthly_fires", "mean"),
        mean_monthly_pm25_tonnes=("mean_monthly_pm25_tonnes", "mean"),
        death_rate=("death_rate", "first"),
        n_cities=("city", "nunique"),
    )
    corr_rows = []
    for level, frame, xcol in [
        ("city_repeated_province_rate", city_join, "mean_monthly_fires"),
        ("province", prov, "mean_monthly_fires"),
        ("city_repeated_province_rate", city_join, "mean_monthly_pm25_tonnes"),
        ("province", prov, "mean_monthly_pm25_tonnes"),
    ]:
        x = frame[xcol].astype(float)
        y = frame["death_rate"].astype(float)
        mask = x.notna() & y.notna()
        if mask.sum() < 4:
            rho, p = np.nan, np.nan
        else:
            res = stats.spearmanr(x[mask], y[mask])
            rho, p = float(res.statistic), float(res.pvalue)
        corr_rows.append(
            {
                "level": level,
                "x": xcol,
                "y": "gbd_ambient_pm_death_rate_2021_2023",
                "n": int(mask.sum()),
                "spearman_rho": rho,
                "spearman_p": p,
            }
        )
    pd.DataFrame(corr_rows).to_csv(OUT / "correlation.csv", index=False)
    prov.to_csv(OUT / "province_health_join.csv", index=False)

    # Sector totals inside 50 km, positive PM2.5, for the sector figure.
    sector = emis[(emis["gas"] == PRIMARY_GAS) & (~emis["is_zero"].astype(bool)) & (emis["radius_km"] == 50)]
    sector_totals = sector.groupby("sector", as_index=False)["emissions_tonnes"].sum().sort_values(
        "emissions_tonnes", ascending=False
    )
    sector_totals.to_csv(OUT / "sector_totals_50km.csv", index=False)

    gbd_plot = ihme[
        (ihme["measure"] == "Deaths")
        & (ihme["metric"] == "Rate")
        & (ihme["rei"].isin(["Ambient particulate matter pollution", "Household air pollution from solid fuels"]))
        & (ihme["year"] == 2023)
    ]
    gbd_plot = gbd_plot.groupby(["location", "rei"], as_index=False)["val"].sum()
    gbd_plot.to_csv(OUT / "gbd_2023_rates.csv", index=False)

    print("trends", len(trends))
    print(concordance_df.to_string(index=False))
    print(ablation.to_string(index=False))
    print(baselines.groupby(["series", "baseline"])[["mae", "rmse"]].mean().to_string())
    print(pd.DataFrame(corr_rows).to_string(index=False))


if __name__ == "__main__":
    main()
