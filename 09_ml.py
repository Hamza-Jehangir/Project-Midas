"""Two analyses on the 20-city tables.

1. Gradient boosting of monthly VIIRS counts, scored against a seasonal naive,
   with SHAP values for season, fire history, industry, and road traffic.
2. Hierarchical clusters of city profiles (fire season, traffic season, industry).

The target is fire detections, not PM2.5 and not deaths.
"""

import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering
from sklearn.decomposition import PCA
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, silhouette_score
from sklearn.preprocessing import StandardScaler

from config import FIG, OUT

FEATURES = ["month", "lag1", "lag12", "industry_pm25_tonnes", "vehicle_km", "road_nox"]
GROUPS = {
    "season": ["month"],
    "fire_history": ["lag1", "lag12"],
    "industry": ["industry_pm25_tonnes"],
    "traffic": ["vehicle_km", "road_nox"],
}


def load_model_frame():
    fires = pd.read_csv(OUT / "fires_city_month_20.csv").sort_values(["city", "year_month"])
    fires["lag1"] = fires.groupby("city")["fire_count"].shift(1)
    fires["lag12"] = fires.groupby("city")["fire_count"].shift(12)
    industry = pd.read_csv(OUT / "industry_city_month_20.csv")
    roads = pd.read_csv(OUT / "roads_city_month.csv")
    frame = fires.merge(
        industry[["city", "year_month", "industry_pm25_tonnes"]],
        on=["city", "year_month"],
        how="left",
    )
    frame = frame.merge(
        roads[["city", "year_month", "vehicle_km", "nox", "pm2_5", "bc", "road_shared"]],
        on=["city", "year_month"],
        how="left",
    )
    frame = frame.rename(columns={"nox": "road_nox", "pm2_5": "road_pm25", "bc": "road_bc"})
    frame["industry_pm25_tonnes"] = frame["industry_pm25_tonnes"].fillna(0.0)
    # Sheikhupura has no road series. Leave vehicle_km and road_nox missing;
    # the tree model can split on missingness, and the write-up names the city.
    return frame


def seasonal_naive_mae(train, test):
    pred = test["lag12"].to_numpy(dtype=float)
    return mean_absolute_error(test["fire_count"], pred)


def city_mean_mae(train, test):
    means = train.groupby("city")["fire_count"].mean()
    pred = test["city"].map(means).to_numpy(dtype=float)
    return mean_absolute_error(test["fire_count"], pred)


def fit_gbm(train):
    # HistGradientBoosting keeps Sheikhupura's missing road fields as missing
    # instead of filling them with zero.
    model = HistGradientBoostingRegressor(
        max_iter=200,
        max_depth=3,
        learning_rate=0.05,
        random_state=23,
    )
    model.fit(train[FEATURES], train["fire_count"])
    return model


def shap_table(model, frame):
    import shap

    sample = frame.dropna(subset=["lag1", "lag12"]).copy()
    explainer = shap.TreeExplainer(model)
    values = explainer.shap_values(sample[FEATURES])
    values = np.asarray(values)
    sample = sample.reset_index(drop=True)
    rows = []
    for city, idx in sample.groupby("city").groups.items():
        idx = list(idx)
        block = values[idx]
        row = {"city": city, "n_months": len(idx)}
        for name, cols in GROUPS.items():
            positions = [FEATURES.index(c) for c in cols]
            row[f"mean_abs_shap_{name}"] = float(np.abs(block[:, positions]).sum(axis=1).mean())
        rows.append(row)
    by_city = pd.DataFrame(rows)
    global_rows = []
    for name, cols in GROUPS.items():
        positions = [FEATURES.index(c) for c in cols]
        global_rows.append(
            {
                "group": name,
                "mean_abs_shap": float(np.abs(values[:, positions]).sum(axis=1).mean()),
            }
        )
    return by_city, pd.DataFrame(global_rows)


def permutation_table(model, test):
    from sklearn.inspection import permutation_importance

    result = permutation_importance(
        model,
        test[FEATURES],
        test["fire_count"],
        n_repeats=10,
        random_state=23,
        scoring="neg_mean_absolute_error",
    )
    rows = []
    for name, cols in GROUPS.items():
        positions = [FEATURES.index(c) for c in cols]
        rows.append({"group": name, "permutation_mae_increase": float(result.importances_mean[positions].sum())})
    return pd.DataFrame(rows)


def run_model(frame):
    usable = frame.dropna(subset=["lag1", "lag12"]).copy()
    usable = usable[usable["year"].between(2021, 2025)]
    train = usable[usable["year"] <= 2023]
    test = usable[usable["year"] >= 2024]
    model = fit_gbm(train)
    pred = model.predict(test[FEATURES])
    rows = [
        {"split": "time_holdout_2024_2025", "model": "gradient_boosting", "mae": mean_absolute_error(test["fire_count"], pred), "n_test": len(test)},
        {"split": "time_holdout_2024_2025", "model": "seasonal_naive", "mae": seasonal_naive_mae(train, test), "n_test": len(test)},
        {"split": "time_holdout_2024_2025", "model": "city_mean", "mae": city_mean_mae(train, test), "n_test": len(test)},
    ]
    loo = []
    for city in sorted(usable["city"].unique()):
        tr = usable[(usable["city"] != city) & (usable["year"] <= 2023)]
        te = usable[(usable["city"] == city) & (usable["year"] >= 2024)]
        if len(tr) < 50 or len(te) < 6:
            continue
        local = fit_gbm(tr)
        loo.append(mean_absolute_error(te["fire_count"], local.predict(te[FEATURES])))
    rows.append(
        {
            "split": "leave_one_city_out_then_2024_2025",
            "model": "gradient_boosting",
            "mae": float(np.mean(loo)) if loo else np.nan,
            "n_test": int(len(loo)),
        }
    )
    scores = pd.DataFrame(rows)
    scores.to_csv(OUT / "ml_scores.csv", index=False)

    try:
        by_city, overall = shap_table(model, usable)
        by_city.to_csv(OUT / "ml_shap_by_city.csv", index=False)
        overall.to_csv(OUT / "ml_shap_overall.csv", index=False)
        print("shap groups")
        print(overall.to_string(index=False))
    except Exception as exc:
        print("shap unavailable:", exc)
        overall = permutation_table(model, test)
        overall.to_csv(OUT / "ml_shap_overall.csv", index=False)
        pd.DataFrame({"city": [], "note": []}).to_csv(OUT / "ml_shap_by_city.csv", index=False)
    print(scores.to_string(index=False))
    return scores


def city_profiles(frame):
    fires = frame.groupby(["city", "month"], as_index=False)["fire_count"].mean()
    roads = frame.dropna(subset=["vehicle_km"]).groupby(["city", "month"], as_index=False)["vehicle_km"].mean()
    industry = frame.groupby("city", as_index=False)["industry_pm25_tonnes"].mean()
    fire_wide = fires.pivot(index="city", columns="month", values="fire_count")
    fire_wide.columns = [f"fire_m{int(c):02d}" for c in fire_wide.columns]
    road_wide = roads.pivot(index="city", columns="month", values="vehicle_km")
    road_wide.columns = [f"road_m{int(c):02d}" for c in road_wide.columns]
    profile = fire_wide.join(road_wide, how="left").join(industry.set_index("city"), how="left")
    return profile


def run_clusters(frame):
    profile = city_profiles(frame)
    missing_road = profile.filter(like="road_").isna().all(axis=1)
    usable = profile.loc[~missing_road].fillna(0.0)
    scaler = StandardScaler()
    scaled = scaler.fit_transform(usable)
    best_k, best_score = 3, -1
    for k in (3, 4, 5):
        labels = AgglomerativeClustering(n_clusters=k).fit_predict(scaled)
        score = silhouette_score(scaled, labels)
        if score > best_score:
            best_k, best_score = k, score
    labels = AgglomerativeClustering(n_clusters=best_k).fit_predict(scaled)
    pca = PCA(n_components=3, random_state=23)
    xy = pca.fit_transform(scaled)
    out = pd.DataFrame(
        {
            "city": usable.index,
            "cluster": labels,
            "pc1": xy[:, 0],
            "pc2": xy[:, 1],
            "pc3": xy[:, 2],
        }
    )
    # Stability: how often a city stays with its original cluster-mates.
    rng = np.random.default_rng(23)
    cities = list(usable.index)
    mate = {city: set(out.loc[out["cluster"] == int(out.loc[out["city"] == city, "cluster"].iloc[0]), "city"]) - {city} for city in cities}
    kept = {city: [] for city in cities}
    for _ in range(40):
        take = rng.choice(cities, size=max(3, int(round(0.8 * len(cities)))), replace=False)
        sub = scaled[usable.index.isin(take)]
        lab = AgglomerativeClustering(n_clusters=min(best_k, len(take) - 1)).fit_predict(sub)
        grouped = {}
        for city, label in zip(take, lab):
            grouped.setdefault(int(label), set()).add(city)
        for city in take:
            mates_now = grouped[next(k for k, v in grouped.items() if city in v)] - {city}
            original = mate[city] & set(take)
            if not original:
                continue
            kept[city].append(len(original & mates_now) / len(original))
    out["stability"] = out["city"].map(lambda c: float(np.mean(kept[c])) if kept[c] else np.nan)
    held = profile.loc[missing_road]
    if len(held):
        extra = pd.DataFrame(
            {"city": held.index, "cluster": np.nan, "pc1": np.nan, "pc2": np.nan, "pc3": np.nan, "stability": np.nan}
        )
        out = pd.concat([out, extra], ignore_index=True)
    out["k"] = best_k
    out["silhouette"] = best_score
    out["pca_variance"] = ";".join(f"{v:.3f}" for v in pca.explained_variance_ratio_)
    out.to_csv(OUT / "ml_clusters.csv", index=False)
    print("k", best_k, "silhouette", round(best_score, 3), "pca", pca.explained_variance_ratio_.round(3))
    print(out.sort_values(["cluster", "city"]).to_string(index=False))


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    frame = load_model_frame()
    run_model(frame)
    run_clusters(frame)


if __name__ == "__main__":
    main()
