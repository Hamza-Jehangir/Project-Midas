"""Figures for the Milestone 3 report. Counts are detections, not concentrations."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from scipy import stats

from config import CITIES, FIG, OUT, PRIMARY_RADIUS_KM
import importlib.util

_spec = importlib.util.spec_from_file_location("agg", Path(__file__).with_name("02_aggregate.py"))
agg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(agg)

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.25,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.titlesize": 12,
    }
)

BLUE = "#0072B2"
ORANGE = "#E69F00"
GREEN = "#009E73"
VERMILLION = "#D55E00"
SKY = "#56B4E9"


def save(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    path = FIG / name
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(path.name)


def fig_seasonality(season):
    cities = [c["city"] for c in CITIES]
    fig, axes = plt.subplots(2, 4, figsize=(12.5, 6.2), sharex=True, sharey=True)
    for ax, city in zip(axes.ravel(), cities):
        part = season[season["city"] == city].sort_values("month")
        colors = [VERMILLION if m in (10, 11) else BLUE for m in part["month"]]
        ax.bar(part["month"], part["mean_fire_count"], color=colors, width=0.8)
        ax.set_title(city)
        ax.set_xticks(range(1, 13, 2))
    axes[0, 0].set_ylabel("Mean detections per month")
    axes[1, 0].set_ylabel("Mean detections per month")
    fig.suptitle(
        "VIIRS fire seasonality inside a 25 km radius\nOctober and November are marked in vermilion",
        fontsize=13,
    )
    fig.tight_layout()
    save(fig, "fig1_seasonality.png")


def fig_timeseries(fires):
    cities = [c["city"] for c in CITIES]
    fig, axes = plt.subplots(2, 4, figsize=(12.5, 6.4), sharex=True)
    for ax, city in zip(axes.ravel(), cities):
        part = fires[(fires["city"] == city) & (fires["radius_km"] == PRIMARY_RADIUS_KM)].sort_values("year_month")
        x = np.arange(len(part))
        y = part["fire_count"].to_numpy(dtype=float)
        ax.plot(x, y, color=BLUE, lw=0.8)
        slope, intercept, _, _ = stats.theilslopes(y, x.astype(float), alpha=0.05)
        ax.plot(x, intercept + slope * x, color=VERMILLION, lw=1.2)
        ax.set_title(f"{city}\nSen {slope * 12:+.2f}/year", fontsize=9)
        ax.set_xticks([0, len(part) // 2, len(part) - 1])
        ax.set_xticklabels([part["year_month"].iloc[i][:4] for i in (0, len(part) // 2, len(part) - 1)])
    axes[0, 0].set_ylabel("Detections")
    axes[1, 0].set_ylabel("Detections")
    fig.suptitle("Monthly VIIRS detections, 25 km radius, with Theil–Sen trend", fontsize=13)
    fig.tight_layout()
    save(fig, "fig2_timeseries.png")


def fig_ranks(ranks):
    part = ranks[ranks["ranking"] == "fires_full_period"]
    cities = [c["city"] for c in CITIES]
    radii = [10, 25, 50]
    matrix = np.zeros((len(cities), len(radii)))
    for i, city in enumerate(cities):
        for j, radius in enumerate(radii):
            matrix[i, j] = part[(part["city"] == city) & (part["radius_km"] == radius)]["rank"].iloc[0]
    fig, ax = plt.subplots(figsize=(7.2, 5.2))
    im = ax.imshow(matrix, cmap="viridis_r", vmin=1, vmax=8)
    ax.set_xticks(range(3), ["10 km", "25 km", "50 km"])
    ax.set_yticks(range(len(cities)), cities)
    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):
            ax.text(j, i, f"{int(matrix[i, j])}", ha="center", va="center", color="white", fontsize=11)
    ax.set_title("City rank by mean monthly VIIRS detections\n1 is the highest count. Rank is not a PM2.5 rank.")
    fig.colorbar(im, ax=ax, label="Rank")
    fig.tight_layout()
    save(fig, "fig3_rank_heatmap.png")


def unique_sector_totals():
    """Sum each asset once if it falls inside 50 km of any study city."""
    emis = pd.read_csv(OUT / "emissions_located.csv")
    emis = emis[(emis["gas"] == "pm2_5") & (~emis["is_zero"].astype(bool))]
    assets = emis.groupby("source_id", as_index=False).agg(
        lat=("lat", "first"), lon=("lon", "first"), sector=("sector", "first")
    )
    keep = np.zeros(len(assets), dtype=bool)
    for city in CITIES:
        dist = agg.haversine_km(assets["lat"].to_numpy(), assets["lon"].to_numpy(), city["lat"], city["lon"])
        keep |= dist <= 50
    near_ids = set(assets.loc[keep, "source_id"])
    sub = emis[emis["source_id"].isin(near_ids)]
    totals = sub.groupby("sector", as_index=False)["emissions_quantity"].sum()
    totals = totals.rename(columns={"emissions_quantity": "emissions_tonnes"}).sort_values(
        "emissions_tonnes", ascending=False
    )
    totals.to_csv(OUT / "sector_totals_50km_unique.csv", index=False)
    return totals


def fig_sectors(totals):
    fig, ax = plt.subplots(figsize=(8, 4.2))
    labels = totals["sector"].str.replace("-", " ").str.replace("_", " ")
    ax.barh(labels[::-1], totals["emissions_tonnes"][::-1], color=GREEN)
    ax.set_xlabel("Modelled PM2.5 (tonnes), 2021–2025")
    ax.set_title("Climate TRACE PM2.5 within 50 km of any study city\nEach asset is counted once")
    fig.tight_layout()
    save(fig, "fig4_emissions_sector.png")


def fig_gbd(gbd):
    order = gbd[gbd["rei"].str.startswith("Ambient")].sort_values("val")["location"]
    ambient = gbd[gbd["rei"].str.startswith("Ambient")].set_index("location").loc[order]
    household = gbd[gbd["rei"].str.startswith("Household")].set_index("location").reindex(order)
    y = np.arange(len(order))
    fig, ax = plt.subplots(figsize=(9, 5.2))
    ax.barh(y - 0.18, ambient["val"], height=0.36, color=BLUE, label="Ambient particulate matter")
    ax.barh(y + 0.18, household["val"].fillna(0), height=0.36, color=ORANGE, label="Household solid fuel")
    ax.set_yticks(y, order)
    ax.set_xlabel("Sum of cause-specific death rates, 2023 (GBD rate units)")
    ax.set_title("IHME GBD 2023 air-pollution deaths by province\nModelled estimates, not city measurements")
    ax.legend(frameon=False)
    fig.tight_layout()
    save(fig, "fig5_gbd_rates.png")


def fig_ablation(ablation):
    labels = {
        "drop_low_confidence": "Low-confidence\nfires removed",
        "drop_night_fires": "Night fires\nremoved",
        "radius_10_vs_50": "10 km versus\n50 km",
        "drop_agriculture_pm25": "Agriculture\nremoved",
        "include_zero_pm25": "Zero-emission\nrows included",
    }
    fig, ax = plt.subplots(figsize=(8.4, 4.4))
    x = np.arange(len(ablation))
    ax.bar(x, ablation["cities_whose_rank_changes"], color=SKY)
    for i, value in enumerate(ablation["cities_whose_rank_changes"]):
        ax.text(i, value + 0.15, str(int(value)), ha="center", va="bottom")
    ax.set_xticks(x, [labels[a] for a in ablation["ablation"]])
    ax.set_ylabel("Cities whose rank changes (of 8)")
    ax.set_ylim(0, 8.6)
    ax.set_title("Ablation: how many city ranks move")
    fig.tight_layout()
    save(fig, "fig6_ablation.png")


def fig_baselines(baselines):
    summary = baselines.groupby(["series", "baseline"], as_index=False)["mae"].mean()
    order = ["city_mean", "seasonal_naive", "ols_trend"]
    nice = {"city_mean": "City mean", "seasonal_naive": "Seasonal naive", "ols_trend": "OLS trend"}
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 4.2), sharey=False)
    titles = {
        "viirs_fire_count_25km": "VIIRS detections, 25 km\nTest years 2023–2025",
        "pm25_tonnes_25km": "PM2.5 tonnes, 25 km\nTest years 2024–2025",
    }
    for ax, series in zip(axes, ["viirs_fire_count_25km", "pm25_tonnes_25km"]):
        part = summary[summary["series"] == series].set_index("baseline").loc[order]
        ax.bar([nice[b] for b in order], part["mae"], color=[BLUE, GREEN, ORANGE])
        ax.set_title(titles[series], fontsize=11)
        ax.set_ylabel("Mean absolute error")
    fig.suptitle("Time-ordered baselines. Lower error is the stronger baseline.", fontsize=13)
    fig.tight_layout()
    save(fig, "fig7_baselines.png")


def main():
    season = pd.read_csv(OUT / "seasonality.csv")
    fires = pd.read_csv(OUT / "fires_city_month.csv")
    ranks = pd.read_csv(OUT / "ranks.csv")
    gbd = pd.read_csv(OUT / "gbd_2023_rates.csv")
    ablation = pd.read_csv(OUT / "ablation.csv")
    baselines = pd.read_csv(OUT / "baselines.csv")
    fig_seasonality(season)
    fig_timeseries(fires)
    fig_ranks(ranks)
    fig_sectors(unique_sector_totals())
    fig_gbd(gbd)
    fig_ablation(ablation)
    fig_baselines(baselines)


if __name__ == "__main__":
    main()
