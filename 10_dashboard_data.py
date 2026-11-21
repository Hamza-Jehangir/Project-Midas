"""Static figures used in the addendum. Dashboard data is written by 12_dashboard_data.py."""

import matplotlib.pyplot as plt
import pandas as pd

from config import FIG, OUT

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
    }
)


def savefig(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / name, dpi=150, bbox_inches="tight")
    plt.close(fig)


def fig_season(fires, roads):
    f = fires.groupby("month")["fire_count"].mean()
    r = roads.dropna(subset=["vehicle_km"]).groupby("month")["vehicle_km"].mean()
    fig, ax1 = plt.subplots(figsize=(8.2, 4.2))
    ax1.bar(f.index, f.values, color="#0072B2", label="VIIRS detections")
    ax2 = ax1.twinx()
    ax2.plot(r.index, r.values / 1e6, color="#D55E00", marker="o", label="Vehicle-km")
    ax2.set_ylim(0, (r.max() / 1e6) * 1.15)
    ax1.set_xlabel("Month")
    ax1.set_ylabel("Mean detections inside 25 km")
    ax2.set_ylabel("Mean vehicle-km (millions)")
    ax1.set_xticks(range(1, 13))
    ax1.set_title("Seasonal profiles, 20 cities\nFires and road activity are not the same calendar")
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, frameon=False, loc="upper left")
    fig.tight_layout()
    savefig(fig, "fig8_fire_vs_road_season.png")


def fig_rank(roads):
    g = roads.groupby("city")["vehicle_km"].mean().sort_values()
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.barh(g.index, g.values / 1e6, color="#009E73")
    ax.set_xlabel("Mean monthly vehicle-km (millions), 2021–2025")
    ax.set_title("Road activity by urban area\nRawalpindi and Islamabad share one area. Confidence is very low.")
    fig.tight_layout()
    savefig(fig, "fig9_vehicle_km_rank.png")


def fig_shap(overall):
    fig, ax = plt.subplots(figsize=(7.2, 4))
    ax.barh(overall["group"], overall["mean_abs_shap"], color="#56B4E9")
    ax.set_xlabel("Mean absolute SHAP (fire detections)")
    ax.set_title("What the fire-count model uses\nAssociation only. Own history dominates.")
    fig.tight_layout()
    savefig(fig, "fig10_shap.png")


def fig_clusters(clusters, cities):
    fig, ax = plt.subplots(figsize=(7.4, 6.2))
    merged = clusters.dropna(subset=["cluster"]).merge(cities, on="city")
    for cluster, part in merged.groupby("cluster"):
        ax.scatter(part["lon"], part["lat"], s=40, label=f"Group {int(cluster)}")
        for row in part.itertuples(index=False):
            ax.annotate(row.city, (row.lon, row.lat), textcoords="offset points", xytext=(4, 4), fontsize=8)
    missing = clusters[clusters["cluster"].isna()]["city"].tolist()
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_title("City groups from fire season, traffic season, and industry")
    ax.legend(frameon=False)
    if missing:
        ax.text(0.02, 0.02, "Not clustered (no road series): " + ", ".join(missing), transform=ax.transAxes, fontsize=8)
    fig.tight_layout()
    savefig(fig, "fig11_clusters.png")


def main():
    fires = pd.read_csv(OUT / "fires_city_month_20.csv")
    roads = pd.read_csv(OUT / "roads_city_month.csv")
    cities = pd.read_csv(OUT / "cities20.csv")
    shap_all = pd.read_csv(OUT / "ml_shap_overall.csv")
    clusters = pd.read_csv(OUT / "ml_clusters.csv")

    fig_season(fires, roads)
    fig_rank(roads)
    fig_shap(shap_all)
    fig_clusters(clusters, cities)
    print("wrote figures to", FIG)


if __name__ == "__main__":
    main()
