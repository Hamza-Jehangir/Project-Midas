"""Write the Milestone 3 Word report from the saved tables and figures.

Run last: it reads the outputs of every other script, including the dashboard
screenshots from 13_dashboard_screenshots.py.
"""

import numpy as np
import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor

from config import FIG, OUT, PROJECT

DOC_PATH = PROJECT / "24I-6034_HamzaFaheem_DS-B_Milestone3.docx"
CITIES8 = ["Lahore", "Karachi", "Faisalabad", "Islamabad", "Rawalpindi", "Multan", "Peshawar", "Quetta"]
MONTHS_LONG = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]

# Figures and tables are numbered in the order they appear in the document.
FIGURES = [
    "baselines", "seasonality", "timeseries", "ranks", "sectors", "gbd",
    "fire_vs_road", "vkm", "shap", "clusters",
    "dash_map", "dash_air", "dash_industry", "dash_roads", "dash_models", "dash_limits",
    "ablation",
]
TABLES = ["steps", "sources", "baselines", "model_a", "fire_trends", "sectors", "pm_trends", "cities20", "ablation"]
F = {key: i + 1 for i, key in enumerate(FIGURES)}
T = {key: i + 1 for i, key in enumerate(TABLES)}


def num(value, digits=2):
    return f"{value:.{digits}f}"


def pfmt(value):
    if value < 0.001:
        return "<0.001"
    return f"{value:.3f}"


def ptext(value):
    return "p < 0.001" if value < 0.001 else f"p = {value:.3f}"


def words(n):
    names = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]
    return names[n] if 0 <= n < len(names) else str(n)


def join_names(names):
    names = list(names)
    if not names:
        return "none"
    if len(names) == 1:
        return names[0]
    return ", ".join(names[:-1]) + " and " + names[-1]


def haversine_km(lat1, lon1, lat2, lon2):
    dlat = np.radians(lat2 - lat1)
    dlon = np.radians(lon2 - lon1)
    a = np.sin(dlat / 2) ** 2 + np.cos(np.radians(lat1)) * np.cos(np.radians(lat2)) * np.sin(dlon / 2) ** 2
    return 2 * 6371 * np.arcsin(np.sqrt(a))


def add_para(doc, text, *, bold=False, italic=False, size=11, space_after=8, center=False):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = bold
    run.italic = italic
    run.font.size = Pt(size)
    run.font.name = "Calibri"
    run.font.color.rgb = RGBColor(0x1C, 0x1C, 0x1C)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.space_before = Pt(0)
    if center:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    return p


def add_lead_para(doc, lead, text):
    p = doc.add_paragraph()
    for content, bold in ((lead + " ", True), (text, False)):
        run = p.add_run(content)
        run.bold = bold
        run.font.size = Pt(11)
        run.font.name = "Calibri"
        run.font.color.rgb = RGBColor(0x1C, 0x1C, 0x1C)
    p.paragraph_format.space_after = Pt(8)
    return p


def add_heading_styled(doc, text, level):
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.color.rgb = RGBColor(0x1C, 0x1C, 0x1C)
        run.font.name = "Calibri"
    return h


def add_caption(doc, text):
    add_para(doc, text, italic=True, size=10, space_after=12)


def add_figure(doc, key, filename, caption, width=6.3):
    doc.add_picture(str(FIG / filename), width=Inches(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_caption(doc, f"Figure {F[key]}. {caption}")


def set_cell(cell, text, bold=False):
    cell.text = ""
    p = cell.paragraphs[0]
    run = p.add_run(str(text))
    run.font.size = Pt(10)
    run.font.name = "Calibri"
    run.bold = bold


def add_table(doc, key, headers, rows, caption):
    add_caption(doc, f"Table {T[key]}. {caption}")
    doc.paragraphs[-1].paragraph_format.space_after = Pt(4)
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    for j, header in enumerate(headers):
        set_cell(table.rows[0].cells[j], header, bold=True)
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            set_cell(table.rows[i + 1].cells[j], value)
    doc.add_paragraph()
    return table


def main():
    trends = pd.read_csv(OUT / "trends.csv")
    ranks = pd.read_csv(OUT / "ranks.csv")
    concordance = pd.read_csv(OUT / "rank_concordance.csv")
    baselines = pd.read_csv(OUT / "baselines.csv")
    ablation = pd.read_csv(OUT / "ablation.csv").set_index("ablation")
    season = pd.read_csv(OUT / "seasonality.csv")
    corr = pd.read_csv(OUT / "correlation.csv")
    sectors = pd.read_csv(OUT / "sector_totals_50km_unique.csv")
    gbd = pd.read_csv(OUT / "gbd_2023_rates.csv")
    provenance = pd.read_csv(OUT / "provenance.csv").set_index("source")
    cities8 = pd.read_csv(OUT / "cities.csv").set_index("city")

    cities20 = pd.read_csv(OUT / "cities20.csv")
    fires20 = pd.read_csv(OUT / "fires_city_month_20.csv")
    industry20 = pd.read_csv(OUT / "industry_city_month_20.csv")
    roads = pd.read_csv(OUT / "roads_city_month.csv")
    road_prov = pd.read_csv(OUT / "roads_provenance.csv").iloc[0]
    grid_month = pd.read_csv(OUT / "fires_grid_month.csv")
    scores = pd.read_csv(OUT / "ml_scores.csv")
    shap = pd.read_csv(OUT / "ml_shap_overall.csv").set_index("group")["mean_abs_shap"]
    clusters = pd.read_csv(OUT / "ml_clusters.csv")

    # Detections that the UTC to PST shift moved into January 2026.
    pst = pd.read_csv(OUT / "fires_primary.csv", usecols=["acq_pst"])["acq_pst"].astype(str)
    jan2026 = int(pst.str.startswith("2026-01").sum())
    located = pd.read_csv(OUT / "emissions_located.csv", usecols=["source_id", "is_zero"])
    positive_assets = located.loc[~located["is_zero"].astype(bool), "source_id"].nunique()
    located_assets = located["source_id"].nunique()

    fire_trends = trends[(trends["series"] == "viirs_fire_count") & (trends["radius_km"] == 25)].set_index("city")
    pm_trends = trends[(trends["series"] == "pm25_tonnes") & (trends["radius_km"] == 25)].set_index("city")
    full_ranks = ranks[ranks["ranking"] == "fires_full_period"]
    base_mean = baselines.groupby(["series", "baseline"])[["mae", "rmse"]].mean()

    def concord(measure, a, b, stat):
        row = concordance[
            (concordance["measure"] == measure) & (concordance["radius_a"] == a) & (concordance["radius_b"] == b)
        ].iloc[0]
        return row[stat]

    def season_value(city, month):
        return float(season[(season["city"] == city) & (season["month"] == month)]["mean_fire_count"].iloc[0])

    def rank_of(city, radius):
        return int(full_ranks[(full_ranks["city"] == city) & (full_ranks["radius_km"] == radius)]["rank"].iloc[0])

    def mean_of(city, radius):
        return float(full_ranks[(full_ranks["city"] == city) & (full_ranks["radius_km"] == radius)]["mean_value"].iloc[0])

    twin_km = haversine_km(*cities8.loc["Islamabad", ["lat", "lon"]], *cities8.loc["Rawalpindi", ["lat", "lon"]])
    overlaps20 = []
    c20 = cities20.to_dict("records")
    for i, a in enumerate(c20):
        for b in c20[i + 1 :]:
            if haversine_km(a["lat"], a["lon"], b["lat"], b["lon"]) < 50:
                overlaps20.append(f"{a['city']}–{b['city']}")

    viirs = provenance.loc["NASA FIRMS VIIRS active fire (SNPP)"]
    emis = provenance.loc["Climate TRACE asset-month emissions"]
    ihme = provenance.loc["IHME Global Burden of Disease 2023 Results"]
    road_area_months = roads[["source_name", "year_month"]].drop_duplicates().shape[0]

    # Sen intervals at 25 km. A bound within rounding of zero still includes zero.
    eps = 1e-9
    fire_incl = fire_trends[(fire_trends["sen_low_per_year"] <= eps) & (fire_trends["sen_high_per_year"] >= -eps)].index
    fire_excl = [c for c in CITIES8 if c not in fire_incl]
    zero_low = [c for c in CITIES8 if c in fire_incl and abs(fire_trends.loc[c, "sen_low_per_year"]) < eps and fire_trends.loc[c, "sen_high_per_year"] > eps]
    zero_high = [c for c in CITIES8 if c in fire_incl and abs(fire_trends.loc[c, "sen_high_per_year"]) < eps and fire_trends.loc[c, "sen_low_per_year"] < -eps]
    small_mk = fire_trends[fire_trends["mk_p"] < 0.1].sort_values("mk_p").index.tolist()
    pm_excl = [c for c in sorted(CITIES8) if pm_trends.loc[c, "sen_low_per_year"] > eps or pm_trends.loc[c, "sen_high_per_year"] < -eps]
    pm_incl = [c for c in sorted(CITIES8) if c not in pm_excl]

    # 20-city summaries.
    fire20_mean = fires20.groupby("city")["fire_count"].mean().sort_values(ascending=False)
    ind20_mean = industry20.groupby("city")["industry_pm25_tonnes"].mean()
    vkm_mean = roads.groupby("city")["vehicle_km"].mean()
    fire_month = fires20.groupby("month")["fire_count"].mean()
    vkm_month = roads.dropna(subset=["vehicle_km"]).groupby("month")["vehicle_km"].mean() / 1e6
    road_areas = roads.groupby("source_name")[["vehicle_km", "pm2_5", "nox", "bc", "co"]].mean()
    area_label = {r["road_name"]: r["city"] for r in c20 if r["road_name"]}
    area_label["Rawalpindi [Islamabad] Urban Area"] = "Rawalpindi–Islamabad"
    top_gas = {gas: area_label[road_areas[gas].idxmax()] for gas in ["pm2_5", "nox", "bc", "co"]}
    if len(set(top_gas.values())) == 1:
        gas_sentence = f"{top_gas['pm2_5']} also leads every road gas: PM2.5, NOx, black carbon, and CO."
    else:
        gas_sentence = f"The leading area is {top_gas['pm2_5']} for PM2.5, {top_gas['nox']} for NOx, {top_gas['bc']} for black carbon, and {top_gas['co']} for CO."
    ind_rank = ind20_mean.sort_values(ascending=False)
    lahore_fire_rank = int(list(fire20_mean.index).index("Lahore")) + 1
    lahore_ind_rank = int(list(ind_rank.index).index("Lahore")) + 1
    month_totals = grid_month.groupby("year_month")["fire_count"].sum()
    busiest_month = month_totals.idxmax()
    busiest_cells = int((grid_month["year_month"] == busiest_month).sum())
    busiest_label = f"{MONTHS_LONG[int(busiest_month[5:]) - 1]} {busiest_month[:4]}"

    def score(split, model):
        return float(scores[scores["split"].str.startswith(split) & (scores["model"] == model)]["mae"].iloc[0])

    gbm_mae = score("time", "gradient_boosting")
    naive_mae = score("time", "seasonal_naive")
    cmean_mae = score("time", "city_mean")
    loco_mae = score("leave", "gradient_boosting")
    n_test = int(scores[scores["split"].str.startswith("time")]["n_test"].iloc[0])
    clustered = clusters.dropna(subset=["cluster"])
    k = int(clusters["k"].iloc[0])
    sil = float(clusters["silhouette"].iloc[0])
    stability = float(clustered["stability"].mean())
    pca_var = [float(v) for v in str(clusters["pca_variance"].iloc[0]).split(";")]
    unclustered = clusters[clusters["cluster"].isna()]["city"].tolist()

    def members(cluster_id):
        return join_names(sorted(clustered.loc[clustered["cluster"] == cluster_id, "city"]))

    sector_rows = [(r.sector.replace("-", " "), f"{r.emissions_tonnes:,.0f}") for r in sectors.itertuples(index=False)]
    top_sector_share = sectors["emissions_tonnes"].iloc[0] / sectors["emissions_tonnes"].sum()

    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    add_para(doc, "DATA ANALYSIS AND VISUALIZATION", bold=True, size=12, center=True, space_after=2)
    add_para(doc, "PHASE 3 — RESEARCH IMPLEMENTATION AND EXPERIMENTAL EVALUATION", bold=True, size=12, center=True, space_after=10)
    add_para(doc, "Visual Analytics of Urban Air Quality:", size=16, center=True, space_after=0)
    add_para(doc, "Implementation on Fire Activity, Modelled Emissions, and Provincial Health Estimates", size=14, center=True, space_after=12)
    add_para(doc, "Hamza Faheem", center=True, space_after=0)
    add_para(doc, "24I-6034", center=True, space_after=0)
    add_para(doc, "BS-DS-5B", center=True, space_after=0)
    add_para(doc, "DS-3001", center=True, space_after=14)

    # ------------------------------------------------------------------ 1
    add_heading_styled(doc, "1. Implementation of the proposed methodology", 1)
    add_para(
        doc,
        "Phase 2 specified a 12-step pipeline and a Deliverable 4 architecture for comparing major Pakistani cities on air quality. Ground monitors, a satellite aerosol or PM2.5 product, meteorology, and official city boundaries were part of that design. Those files are not in the project. Phase 3 asks for the methodology to be implemented and for any change to be written down. This section records the change and then maps each of the 12 steps onto what was actually run.",
    )
    add_para(
        doc,
        "The primary measurable is NASA FIRMS VIIRS active-fire detections from 2016 through 2025. The MODIS fire archive was not used. It records the same active fires at about 1 km, with fewer night detections, so it would have repeated VIIRS rather than added a new measurement. Aerosol optical depth is not in either fire file and is not analysed. Climate TRACE v5.12.0 supplies two context layers. The first is monthly emissions of PM2.5, NOx, and CO from located industrial, power, fossil-fuel, and agricultural assets; the three gas files share the same assets and months. The second is road transportation by urban area: monthly vehicle-kilometres with PM2.5, NOx, black carbon, and CO. IHME GBD 2023 death and DALY estimates are the health layer. They are provincial, annual, and modelled. The only years present in all sources are 2021, 2022, and 2023. Full-period trends are therefore reported inside each source. A COVID-19 break is not tested, because both Climate TRACE files begin in 2021 and there is no concentration series.",
    )
    add_para(
        doc,
        "The study runs at two scales. The radius experiments (trends, rank stability, baselines, and ablations) use eight cities: Lahore, Karachi, Faisalabad, Islamabad, Rawalpindi, Multan, Peshawar, and Quetta. Official boundaries were not available. Each of these cities is represented by its centroid and by three declared radii, 10 km, 25 km, and 50 km, plus a 0.25 degree grid for the map. The radii are proxies for a tight urban core, a wider city, and a peri-urban disc. They are not administrative boundaries. The 25 km radius is the primary reported representation. The working set was then extended to twenty cities at the 25 km radius for the fire and industry layers, the road layer, the two machine-learning models, and the interactive dashboard. Islamabad and Rawalpindi are about "
        + num(twin_km, 1)
        + f" km apart, so their circles overlap at every radius used here. In the twenty-city set, {words(len(overlaps20))} pairs of 25 km circles overlap ({join_names(overlaps20)}). Counts inside overlapping circles are not independent.",
    )
    add_para(doc, "What changed relative to Phase 2, and what was still carried out:", space_after=4)
    add_table(
        doc,
        "steps",
        ["Step", "Phase 2 intent", "What was implemented"],
        [
            ["1–2", "City comparison on PM2.5, with ground, satellite, weather, and boundaries", "Same questions. The measurable is fire detections. Industrial and road emissions and GBD are context and outcome, not substitutes for PM2.5."],
            ["3", "QA, Pakistan Standard Time, no silent interpolation", "VIIRS kept if vegetation and confidence is nominal or high. Timestamps shifted from UTC to PST, and the partial January 2026 month this creates is dropped. Emission rows without coordinates dropped. Months with no detection filled as zero and labelled as such."],
            ["4", "Season, lags, meteorology, several city geometries", "Calendar month, day versus night, sector, and the three radii for eight cities. Twenty cities at 25 km. Road urban areas joined by name. No meteorological fields were available."],
            ["5", "Theil–Sen, Mann–Kendall, rank stability, optional fusion", "Theil–Sen and Mann–Kendall on monthly series. Spearman and Kendall concordance across radii. Hierarchical clustering of twenty city profiles. No satellite-to-ground fusion, because there is no ground series."],
            ["6", "City mean, OLS, seasonal naive, and SARIMA", "City mean, OLS, and seasonal naive for eight cities. A gradient-boosted model (Model A) for twenty cities, explained with SHAP. SARIMA was not fit: statsmodels is not installed, and seasonal naive was already the baseline a more complex model had to beat."],
            ["7–8", "Time-ordered validation; MAE, RMSE, Sen interval, rank correlation", "Fires trained through 2022 and tested on 2023–2025. Emissions trained through 2023 and tested on 2024–2025. Model A trained on 2021–2023, tested on 2024–2025, and again with each city left out of training. No station-level cross-validation."],
            ["9–11", "Do not mix AOD ranks with PM2.5 ranks. Ablate components. Publish failures.", "Fire ranks are never presented as PM2.5 ranks. Ablations cover confidence, night detections, radius, agriculture, and zero-emission rows. Sparse cities, overlapping circles, the shared road area, and Model A's loss to the seasonal naive are reported."],
            ["12", "Clean tables, figures, and an interactive view that shows uncertainty", f"Summary tables in Implementation/outputs, {len([k for k in FIGURES if not k.startswith('dash_')])} analysis figures, and a six-page interactive dashboard (Implementation/dashboard/index.html), shown in {len([k for k in FIGURES if k.startswith('dash_')])} screenshots in Section 4.5. The dashboard states its limits; it does not show Sen intervals or a radius choice."],
        ],
        "Phase 2 steps and what was implemented in Phase 3.",
    )
    add_para(
        doc,
        "Claims that the Phase 2 decision rules already forbid are not made. There is no city PM2.5 ranking, no AQI forecast claim, and no statement that fires, traffic, or an industrial asset caused a death. Associations are described as associations.",
    )

    # ------------------------------------------------------------------ 2
    add_heading_styled(doc, "2. Datasets, preprocessing, and experimental setup", 1)
    add_para(
        doc,
        f"VIIRS entered with {int(viirs['rows_in']):,} detections and left the primary set with {int(viirs['rows_out']):,}. The kept rows are vegetation fires (type 0) with nominal or high confidence. Low-confidence vegetation detections, 81,554 rows, were written to a side file and used only in the ablation. Acquisition time is stored as UTC; five hours were added before the month was assigned, so the month label is Pakistan Standard Time. That shift moves {jan2026} detections from the evening of 31 December 2025 into January 2026. The study period ends in December 2025, so that partial month is dropped from every city series and from the map grid. A detection is a hotspot, reported with fire radiative power in megawatts. It is not a concentration.",
    )
    add_para(
        doc,
        f"The three Climate TRACE asset files contain {int(emis['rows_in']):,} asset-months. Rows without coordinates, 229,320 of them, were dropped. The located rows cover {located_assets:,} assets, including assets that report only zero quantities. Zero-quantity rows were kept in the working file and excluded from the primary totals; the primary positive, located set has {int(emis['rows_out']):,} rows from {positive_assets:,} assets. Quantities are modelled tonnes per month for PM2.5, NOx, or CO, version v5.12.0, limited to Pakistan. PM2.5 is the series used for trends and baselines. NOx and CO remain in the cleaned file as part of the same dataset.",
    )
    add_para(
        doc,
        f"The Climate TRACE road-transportation files hold {int(road_prov['rows_in']):,} rows for {int(road_prov['urban_areas'])} functional urban areas, monthly from January 2021 to December 2025, for PM2.5, NOx, black carbon, and CO. PM10 was requested and was not in the download. Most rows have no coordinates, so the road layer is joined to cities by urban-area name rather than by the 25 km circle. {int(road_prov['matched_areas'])} urban areas match 19 of the twenty cities. Sheikhupura has no urban area of that name and has no road series. Rawalpindi and Islamabad are one area, Rawalpindi [Islamabad] Urban Area, so both cities receive the same totals and are flagged as shared. Every matched row carries a confidence rating of very low.",
    )
    add_para(
        doc,
        f"IHME GBD 2023 contributed {int(ihme['rows_in']):,} rows, of which {int(ihme['rows_out']):,} were kept: deaths and DALYs, number and rate, for air pollution, ambient particulate matter, household solid fuel, and ambient ozone, all ages and both sexes, 2016–2023. Cause-specific death rates were summed across the six causes in the extract. Averaging them would have understated the combined burden. The file’s lower and upper bounds were not added together, because a sum of intervals is not a combined interval. GBD rates are modelled provincial estimates. Ambient-PM estimates in GBD are themselves informed by pollution models, so they are not an independent check on the fire or emissions layers.",
    )
    add_para(
        doc,
        "The twenty cities are Karachi, Lahore, Faisalabad, Rawalpindi, Gujranwala, Peshawar, Multan, Hyderabad, Islamabad, Quetta, Bahawalpur, Sargodha, Sialkot, Larkana, Sheikhupura, Rahim Yar Khan, Jhang, Dera Ghazi Khan, Gujrat, and Kasur. Populations for the ten million-plus cities are the city figures in the Pakistan Bureau of Statistics National Census Report 2023; the other ten are left blank rather than estimated. Fire counts and industrial PM2.5 inside 25 km were recomputed for the twenty cities into separate files, so the eight-city tables are not overwritten.",
    )
    add_table(
        doc,
        "sources",
        ["Source", "Rows in", "Rows in the primary analysis", "Role"],
        [
            ["NASA FIRMS VIIRS SNPP, collection 2", f"{int(viirs['rows_in']):,}", f"{int(viirs['rows_out']):,}", "Primary measurable"],
            ["Climate TRACE v5.12.0 assets, three gases", f"{int(emis['rows_in']):,}", f"{int(emis['rows_out']):,}", "Context: modelled tonnes"],
            ["Climate TRACE v5.12.0 road transport, four gases", f"{int(road_prov['rows_in']):,}", f"{road_area_months:,} area-months ({int(road_prov['matched_areas'])} areas)", "Context: modelled traffic"],
            ["IHME GBD 2023", f"{int(ihme['rows_in']):,}", f"{int(ihme['rows_out']):,}", "Provincial health outcome"],
        ],
        "Sources, row counts, and the role each plays.",
    )
    add_para(
        doc,
        "Every plotted number in this document is taken from a CSV under Implementation/outputs. The raw files were not overwritten. City-month fire counts use a complete month index from January 2016 to December 2025, and a month with no kept detection is stored as zero. Emission months with no positive tonnes inside a radius are treated as zero in the trend and baseline series. That choice is stated because a zero month is an absence of positive modelled activity inside the circle, not a monitored concentration of zero.",
    )
    add_para(
        doc,
        "The experimental split is time-ordered. For the eight-city fire baselines, months through December 2022 are the training window and January 2023 through December 2025 are the test window. For PM2.5 tonnes, the training window ends in December 2023 and the test window is 2024–2025. Model A uses road inputs that begin in 2021, so it trains on 2021–2023 and is tested on 2024–2025. No random split was used. Records from the same city stay in their own series, so a month is not used both to train and to score that city.",
    )

    # ------------------------------------------------------------------ 3
    add_heading_styled(doc, "3. Baseline evaluation", 1)
    add_para(
        doc,
        "Three baselines were scored on the eight-city 25 km series. The city-mean baseline predicts every test month with the training mean. The seasonal-naive baseline predicts a month with the value from twelve months earlier. The OLS baseline fits a straight line on the training months and extends it into the test window. SARIMA was not fit. Error is mean absolute error and root mean squared error, averaged across the eight cities.",
    )
    fire_b = base_mean.loc["viirs_fire_count_25km"]
    pm_b = base_mean.loc["pm25_tonnes_25km"]
    add_table(
        doc,
        "baselines",
        ["Series", "Baseline", "Mean MAE", "Mean RMSE"],
        [
            ["VIIRS detections, test 2023–2025", "City mean", num(fire_b.loc["city_mean", "mae"]), num(fire_b.loc["city_mean", "rmse"])],
            ["VIIRS detections, test 2023–2025", "Seasonal naive", num(fire_b.loc["seasonal_naive", "mae"]), num(fire_b.loc["seasonal_naive", "rmse"])],
            ["VIIRS detections, test 2023–2025", "OLS trend", num(fire_b.loc["ols_trend", "mae"]), num(fire_b.loc["ols_trend", "rmse"])],
            ["PM2.5 tonnes, test 2024–2025", "City mean", num(pm_b.loc["city_mean", "mae"]), num(pm_b.loc["city_mean", "rmse"])],
            ["PM2.5 tonnes, test 2024–2025", "Seasonal naive", num(pm_b.loc["seasonal_naive", "mae"]), num(pm_b.loc["seasonal_naive", "rmse"])],
            ["PM2.5 tonnes, test 2024–2025", "OLS trend", num(pm_b.loc["ols_trend", "mae"]), num(pm_b.loc["ols_trend", "rmse"])],
        ],
        "Time-ordered baselines, eight cities, 25 km. Errors are averaged across cities.",
    )
    best_fire_mae = fire_b["mae"].idxmin()
    rmse_order = fire_b["rmse"].sort_values()
    nice = {"city_mean": "city mean", "seasonal_naive": "seasonal naive", "ols_trend": "straight-line trend"}
    rmse_text = ", ".join(f"{nice[b]} {num(v)}" for b, v in rmse_order.items())
    add_para(
        doc,
        f"On fire counts, the {nice[best_fire_mae]} has the lowest mean absolute error ({num(fire_b.loc[best_fire_mae, 'mae'])} detections). Root mean squared error puts the three within {num(rmse_order.iloc[-1] - rmse_order.iloc[0])} detections of each other ({rmse_text}), so no baseline is clearly better on large misses. The straight-line forecast is worse than the city mean on absolute error. On modelled PM2.5 tonnes, the city mean is the strongest of the three on both metrics (MAE {num(pm_b.loc['city_mean', 'mae'])} tonnes). Phase 2 accepts a forecast claim only when a model beats the seasonal naive on a future hold-out and errors are reported by city and season. No model does that on absolute error, and the differences in squared error are under one detection. No forecast claim is made. Figure {F['baselines']} shows the absolute errors.",
    )
    add_figure(
        doc,
        "baselines",
        "fig7_baselines.png",
        "Mean absolute error of the three baselines. Seasonal naive is slightly stronger on fire-count MAE. The city mean is stronger on PM2.5 tonnes. OLS does not improve mean absolute error on either series.",
    )
    add_heading_styled(doc, "3.1 Model A: gradient boosting as a fourth comparison", 2)
    add_para(
        doc,
        "Model A is a gradient-boosted tree model (scikit-learn HistGradientBoostingRegressor, 200 trees of depth 3, learning rate 0.05) that predicts the monthly fire count inside 25 km of each of the twenty cities. Its inputs are the calendar month, the previous month's count, the count in the same month a year earlier, industrial PM2.5 tonnes inside 25 km, road vehicle-kilometres, and road NOx. Sheikhupura's missing road inputs are left missing rather than set to zero, which this model type can handle. It is scored against the seasonal naive and the city mean on the same twenty cities and months, and once more with each city left out of training to check whether it transfers to a city it has not seen.",
    )
    add_table(
        doc,
        "model_a",
        ["Model, twenty cities, test 2024–2025", "MAE (detections per city-month)"],
        [
            ["Seasonal naive (same month last year)", num(naive_mae)],
            ["Model A, gradient boosting", num(gbm_mae)],
            ["Model A, each city left out of training", num(loco_mae)],
            ["City mean of 2021–2023", num(cmean_mae)],
        ],
        f"Model A against two baselines. {n_test} test city-months. These errors use twenty cities and a 2021–2023 training window, so they are not on the same footing as Table {T['baselines']}.",
    )
    add_para(
        doc,
        f"Model A misses by {num(gbm_mae)} detections per city-month, against {num(naive_mae)} for the seasonal naive. It beats the city mean ({num(cmean_mae)}) but not the seasonal naive, and it is slightly worse again ({num(loco_mae)}) on cities it was not trained on. By the Phase 2 rule, no forecast claim is made. The model is still useful as a description of which inputs track the fire count, which Section 4.4 reports through SHAP values.",
    )

    # ------------------------------------------------------------------ 4
    add_heading_styled(doc, "4. Graphical results", 1)
    add_para(
        doc,
        "The figures below are the experimental results. They describe fire detections, modelled tonnes, modelled traffic, and provincial modelled death rates. They do not describe monitored PM2.5.",
    )
    add_heading_styled(doc, "4.1 Fire activity in the eight cities", 2)
    add_para(
        doc,
        f"Seasonality at 25 km is not one national calendar. Lahore’s mean monthly count peaks in May ({num(season_value('Lahore', 5), 0)} detections) and is also high in October ({num(season_value('Lahore', 10), 0)}) and November ({num(season_value('Lahore', 11), 0)}). Multan’s highest month is November ({num(season_value('Multan', 11), 0)}). Faisalabad peaks in December ({num(season_value('Faisalabad', 12), 0)}) and February ({num(season_value('Faisalabad', 2), 0)}), not in October. Islamabad peaks in June ({num(season_value('Islamabad', 6), 0)}) and May ({num(season_value('Islamabad', 5), 0)}). Quetta stays near zero in every month (annual monthly mean {num(mean_of('Quetta', 25), 2)}). October and November are marked on Figure {F['seasonality']} so this difference is visible.",
    )
    add_figure(
        doc,
        "seasonality",
        "fig1_seasonality.png",
        "Mean monthly VIIRS detections inside 25 km, 2016–2025. October and November are vermilion. The post-monsoon peak is clear in Lahore and Multan and is not the dominant season in Islamabad or Faisalabad.",
    )
    if not fire_excl:
        interval_sentence = "At 25 km, every city’s Sen interval for fire counts includes zero."
    else:
        interval_sentence = f"At 25 km, the Sen interval for fire counts excludes zero for {join_names(fire_excl)} and includes zero for the other cities."
    edge_parts = []
    if zero_low:
        edge_parts.append(f"for {join_names(zero_low)} zero is the lower end of the interval")
    if zero_high:
        edge_parts.append(f"for {join_names(zero_high)} it is the upper end")
    edge_text = "; ".join(edge_parts)
    edge_sentence = (" " + edge_text[0].upper() + edge_text[1:] + ", so those series lean in one direction without excluding zero.") if edge_parts else ""
    mk_sentence = (
        " Mann–Kendall p-values are smaller for " + join_names([f"{c} ({ptext(fire_trends.loc[c, 'mk_p'])})" for c in small_mk]) + "."
        if small_mk
        else ""
    )
    add_para(
        doc,
        "Theil–Sen slopes were estimated on the monthly counts. Because many months are at or near zero, the median pairwise slope is zero for several cities even when a few years contain tall spikes. The pre-specified uncertainty object is the Sen interval. "
        + interval_sentence
        + edge_sentence
        + mk_sentence
        + f" Under the Phase 2 rule that a trend claim needs an interval that is part of the claim, a monotonic long-term change in fire counts is not asserted. Figure {F['timeseries']} draws the Sen line so the flat fits are visible rather than hidden.",
    )
    trend_rows = []
    for city in CITIES8:
        row = fire_trends.loc[city]
        trend_rows.append([city, num(row["mean"], 1), num(row["sen_slope_per_year"], 2), f"{num(row['sen_low_per_year'], 2)} to {num(row['sen_high_per_year'], 2)}", pfmt(row["mk_p"])])
    add_table(
        doc,
        "fire_trends",
        ["City", "Mean monthly count", "Sen slope per year", "Sen 95% interval", "Mann–Kendall p"],
        trend_rows,
        "VIIRS fire counts inside 25 km, January 2016 to December 2025. A Sen interval that includes zero does not support a trend claim.",
    )
    add_figure(
        doc,
        "timeseries",
        "fig2_timeseries.png",
        f"Monthly detections at 25 km and the Theil–Sen line. Spikes are seasonal pulses. The line is the robust slope, which is near zero where the interval in Table {T['fire_trends']} includes zero.",
    )
    add_para(
        doc,
        f"City order depends on the radius. Over the full fire record, Karachi ranks {rank_of('Karachi', 10)} at 10 km and {rank_of('Karachi', 50)} at 50 km. Faisalabad ranks {rank_of('Faisalabad', 10)} at 10 km and {rank_of('Faisalabad', 50)} at 50 km. Quetta remains last at all three radii. Spearman concordance of the eight-city fire ranking is {num(concord('fires_full_period', 10, 25, 'spearman_rho'), 2)} between 10 and 25 km (p = {num(concord('fires_full_period', 10, 25, 'spearman_p'), 2)}), {num(concord('fires_full_period', 10, 50, 'spearman_rho'), 2)} between 10 and 50 km (p = {num(concord('fires_full_period', 10, 50, 'spearman_p'), 2)}), and {num(concord('fires_full_period', 25, 50, 'spearman_rho'), 2)} between 25 and 50 km (p = {num(concord('fires_full_period', 25, 50, 'spearman_p'), 3)}). Kendall’s tau between 10 and 50 km is {num(concord('fires_full_period', 10, 50, 'kendall_tau'), 2)}. Dividing counts by the area of the circle does not change these correlations: within one radius every city is divided by the same area, so the ranking at that radius is unchanged. The instability is a change in which landscape sits inside the circle. Mean counts at 25 km are {num(mean_of('Lahore', 25), 1)} for Lahore and {num(mean_of('Karachi', 25), 1)} for Karachi. That Lahore–Karachi gap reverses at 10 km, where Karachi’s mean is {num(mean_of('Karachi', 10), 2)} and Lahore’s is {num(mean_of('Lahore', 10), 2)}.",
    )
    add_figure(
        doc,
        "ranks",
        "fig3_rank_heatmap.png",
        "Rank of mean monthly VIIRS detections. Rank 1 is the highest count. These ranks are not PM2.5 ranks and are not stable between 10 km and 50 km.",
    )

    add_heading_styled(doc, "4.2 Industrial emissions and provincial health", 2)
    add_para(
        doc,
        "Modelled PM2.5 inside 50 km of any of the eight cities, counting each asset once so that the Islamabad–Rawalpindi overlap is not double-counted, is dominated by manufacturing. The sector totals for 2021–2025 are listed below. These are tonnes emitted in the model, not micrograms per cubic metre in the city.",
    )
    add_table(doc, "sectors", ["Sector", "Modelled PM2.5 (tonnes)"], sector_rows, "Climate TRACE PM2.5 for assets within 50 km of at least one of the eight cities. Each asset is counted once.")
    add_figure(
        doc,
        "sectors",
        "fig4_emissions_sector.png",
        f"Sector split of modelled PM2.5. Manufacturing is the largest term inside the 50 km discs ({top_sector_share:.0%}). Agriculture is a smaller term in this emissions file, which is a different quantity from the crop-fire counts in Figure {F['seasonality']}.",
    )
    pm_rows = []
    for city in CITIES8:
        row = pm_trends.loc[city]
        pm_rows.append([city, num(row["mean"], 1), num(row["sen_slope_per_year"], 2), f"{num(row['sen_low_per_year'], 2)} to {num(row['sen_high_per_year'], 2)}"])
    add_para(
        doc,
        f"At 25 km, the Sen interval for monthly PM2.5 tonnes excludes zero for {join_names(pm_excl)}. It includes zero for {join_names(pm_incl)}. The series is only five years long, and it is a model. A slope in tonnes is reported as a property of the Climate TRACE extract. It is not reported as a change in air quality.",
    )
    add_table(
        doc,
        "pm_trends",
        ["City", "Mean monthly tonnes", "Sen slope per year", "Sen 95% interval"],
        pm_rows,
        "Positive modelled PM2.5 tonnes inside 25 km, 2021–2025. Intervals that exclude zero still describe the emissions model, not monitored PM2.5.",
    )
    ambient = gbd[gbd["rei"].str.startswith("Ambient")].set_index("location")["val"]
    household = gbd[gbd["rei"].str.startswith("Household")].set_index("location")["val"]
    add_para(
        doc,
        f"In the 2023 GBD extract, the summed cause-specific ambient-PM death rate is highest in Sindh ({num(ambient['Sindh'], 1)}) and Islamabad Capital Territory ({num(ambient['Islamabad Capital Territory'], 1)}), then Punjab ({num(ambient['Punjab'], 1)}). Household solid-fuel rates are highest in Gilgit-Baltistan ({num(household['Gilgit-Baltistan'], 1)}) and Azad Jammu and Kashmir ({num(household['Azad Jammu & Kashmir'], 1)}), and lowest in Islamabad ({num(household['Islamabad Capital Territory'], 1)}). The two risks do not rank provinces in the same order. Gilgit-Baltistan and Azad Jammu and Kashmir have no study city; they are shown so the household burden outside the study cities is not dropped. The dashboard's Industry page adds the 2016–2023 trend for each province.",
    )
    add_figure(
        doc,
        "gbd",
        "fig5_gbd_rates.png",
        "Sum of cause-specific GBD death rates in 2023. Ambient particulate matter and household solid fuel are separate risks. Values are provincial modelled estimates.",
    )

    add_heading_styled(doc, "4.3 Twenty cities and road transport", 2)
    top3 = list(fire20_mean.index[:3])
    add_para(
        doc,
        f"Across the twenty cities, the highest mean monthly fire counts inside 25 km are in {join_names([f'{c} ({num(fire20_mean[c], 1)})' for c in top3])}. Lahore is {lahore_fire_rank}th of twenty and Quetta is last ({num(fire20_mean['Quetta'], 1)}). Several of the leading cities sit in the central Punjab crop belt, and Sheikhupura and Kasur overlap Lahore's circle, so their counts share detections. The industrial layer orders the same cities differently: {join_names([f'{c} ({num(ind_rank[c], 1)} t)' for c in ind_rank.index[:3]])} have the most modelled industrial PM2.5 per month inside 25 km, while Lahore is {lahore_ind_rank}th ({num(ind_rank['Lahore'], 1)} t). Road activity orders them a third way. Table {T['cities20']} puts the three layers side by side.",
    )
    city_rows = []
    pop = cities20.set_index("city")["population_2023"]
    cl_map = clusters.set_index("city")["cluster"]
    for city in fire20_mean.index:
        vk = vkm_mean.get(city, np.nan)
        cl = cl_map.get(city, np.nan)
        city_rows.append(
            [
                city,
                "–" if pd.isna(pop[city]) else num(pop[city] / 1e6, 2),
                num(fire20_mean[city], 1),
                num(ind20_mean.get(city, 0.0), 1),
                "no series" if pd.isna(vk) else f"{vk / 1e6:,.0f}",
                "not grouped" if pd.isna(cl) else str(int(cl)),
            ]
        )
    add_table(
        doc,
        "cities20",
        ["City", "Population 2023 (million)", "Fires per month, 25 km", "Industrial PM2.5 t per month, 25 km", "Vehicle-km per month (million)", "Model B group"],
        city_rows,
        "Twenty-city summary, sorted by fire count. Fires cover 2016–2025; industry and roads cover 2021–2025. Rawalpindi and Islamabad share one road area.",
    )
    fire_peak = int(fire_month.idxmax())
    add_para(
        doc,
        f"Figure {F['fire_vs_road']} compares the mean seasonal profile. Fire detections inside 25 km peak in {MONTHS_LONG[fire_peak - 1]} ({num(fire_month[fire_peak], 1)} per city) and are also high in October ({num(fire_month[10], 1)}) and November ({num(fire_month[11], 1)}); they fall to {num(fire_month[8], 1)} in August. Mean road vehicle-kilometres stay high in every month, between {vkm_month.min():,.0f} million in {MONTHS_LONG[int(vkm_month.idxmin()) - 1]} and {vkm_month.max():,.0f} million in {MONTHS_LONG[int(vkm_month.idxmax()) - 1]}. The road axis starts at zero so that this small relative swing is not exaggerated. The two calendars are not the same. That is the concrete version, on these files, of the disagreement between a fire-season account and a traffic account: they describe different monthly shapes, and this study does not assign either one as the cause of smog.",
    )
    add_figure(
        doc,
        "fire_vs_road",
        "fig8_fire_vs_road_season.png",
        "Mean monthly VIIRS detections inside 25 km of the twenty cities, and mean Climate TRACE vehicle-kilometres for the matched urban areas. Road activity is high all year. Fire detections are not.",
    )
    add_para(
        doc,
        f"Lahore and Karachi are the two largest road areas by vehicle-kilometres, followed by the shared Rawalpindi–Islamabad area (Figure {F['vkm']}). {gas_sentence} Road emissions here are activity multiplied by modelled emission factors, so the gas rankings follow vehicle-kilometres closely and do not add an independent measurement.",
    )
    add_figure(
        doc,
        "vkm",
        "fig9_vehicle_km_rank.png",
        "Mean monthly vehicle-kilometres, 2021–2025. Rawalpindi and Islamabad share one urban area, so they have the same bar. Confidence on these estimates is very low.",
    )

    add_heading_styled(doc, "4.4 What Model A uses, and how the cities group (Model B)", 2)
    add_para(
        doc,
        f"Mean absolute SHAP values on Model A are {num(shap['fire_history'], 1)} detections for fire history, {num(shap['traffic'], 1)} for traffic, {num(shap['industry'], 1)} for industry, and {num(shap['season'], 1)} for the calendar month (Figure {F['shap']}). The same-month-last-year term sits inside fire history, so the seasonal cycle is mostly carried there rather than by the month number. Traffic is associated with the prediction more than industrial tonnes are. Neither association is a cause, and neither is a share of PM2.5.",
    )
    add_figure(
        doc,
        "shap",
        "fig10_shap.png",
        "Mean absolute SHAP by input group for the fire-count model. Fire history dominates. Traffic exceeds industry. These are associations inside the model.",
        width=5.6,
    )
    add_para(
        doc,
        f"Model B gives each city its 12-month fire cycle, its 12-month vehicle-kilometre cycle, and its mean industrial PM2.5, standardises them, and groups the cities with hierarchical clustering. Of three, four, and five groups, {words(k)} groups had the highest silhouette ({num(sil, 2)}), which is a modest separation. Group 1 is {members(1)}. Group 2 is {members(2)}. The remaining clustered cities are group 0. {join_names(unclustered)} is not clustered because it has no road series. Repeating the clustering on 40 random 80 percent subsets, a city keeps on average {stability:.0%} of its original neighbours, so the groups describe this sample and are not a stable typology. The first two principal components hold {pca_var[0]:.0%} and {pca_var[1]:.0%} of the variation. The grouping does put Karachi and Lahore together and leaves the other large cities in a broader group, which is a partial answer to the literature's concentration on those two cities: on these three profiles, most of the twenty do not resemble that pair.",
    )
    add_figure(
        doc,
        "clusters",
        "fig11_clusters.png",
        f"The {words(k)} groups drawn at city centroids. Group 1 is {members(1)}. Group 2 is {members(2)}. Group 0 is the broader set. {join_names(unclustered)} is named and not coloured.",
        width=5.6,
    )

    add_heading_styled(doc, "4.5 Interactive dashboard", 2)
    add_para(
        doc,
        "The final visual product is the Urban Air Quality Atlas in Implementation/dashboard/index.html. It is a single page built with Leaflet for maps and D3 for charts. Its data are written as script files by 12_dashboard_data.py, so it opens directly from disk without a web server; only the grey basemap tiles need an internet connection. A left rail switches between six pages. A city selector in the top bar is shared by every page, and clicking a city on any chart or map selects it everywhere. A light and dark theme switch is included. Every page states what its numbers are and are not. The screenshots below show the pages with Lahore selected.",
    )
    add_lead_para(
        doc,
        "Map.",
        f"The front page is a map of Pakistan with the monthly 0.25 degree grid of VIIRS fire detections from January 2016 to December 2025, on a logarithmic colour scale. A timeline at the bottom shows the national monthly total as small bars; the user can click or drag along it, step month by month, or press play. The map opens on the busiest month, {busiest_label}, with {month_totals.max():,} detections in {busiest_cells} active cells. Layer switches add the twenty city centroids, the 25 km analysis circles, Climate TRACE manufacturing, power, and fossil-fuel point sources sized by modelled tonnes, province borders, and the basemap. Agricultural emissions are area sources and are not drawn as points. A side panel lists the five cities with the most detections inside 25 km that month and a card for the selected city.",
    )
    add_figure(doc, "dash_map", "dash_map.png", f"Dashboard, Map page, {busiest_label}. Squares are fire detections per 0.25 degree cell, not PM2.5.")
    add_lead_para(
        doc,
        "Air.",
        "This page covers the selected city's fire detections inside 25 km. Four headline numbers give the national total, the city's monthly mean and its rank of twenty, its peak calendar month, and the share of its detections that fall in October and November. The charts are the monthly series with a 12-month rolling mean, a year-by-month heat map, the average calendar month with October and November marked, and a ranking of all twenty cities that can be clicked to switch city. Side notes give the busiest and quietest year, whether the peak fits the post-monsoon smog season, the number of empty months stored as zero, and which neighbouring circles overlap this one.",
    )
    add_figure(doc, "dash_air", "dash_air.png", "Dashboard, Air page. Lahore peaks in May, with a second peak in October and November; its circle overlaps Kasur and Sheikhupura.")
    add_lead_para(
        doc,
        "Industry.",
        "The industry and health page shows the selected city's modelled industrial PM2.5 inside 25 km by month, a twenty-city comparison, and the sector split for assets within 50 km of the original eight cities. The health half shows the GBD death rate attributed to air pollution for every province from 2016 to 2023, with a switch between ambient particulate matter and household solid fuel, and a 2023 chart that sets the two risks side by side. The selected city's province is drawn in bold.",
    )
    add_figure(doc, "dash_industry", "dash_industry.png", "Dashboard, Industry page. Industrial tonnes are modelled; GBD rates are provincial modelled estimates.", width=5.6)
    add_lead_para(
        doc,
        "Roads.",
        "The road page shows the selected urban area's monthly vehicle-kilometres with the axis starting at zero, a ranking of the eighteen urban areas with Rawalpindi and Islamabad as one bar, a two-calendar chart that puts the city's fire season above its traffic season, and a dot chart that places the city against every other area for PM2.5, NOx, black carbon, and CO. Side notes give the traffic swing in percent against the fire swing as a multiple, and repeat that every road row is rated very low confidence.",
    )
    add_figure(doc, "dash_roads", "dash_roads.png", "Dashboard, Roads page. Lahore leads every road gas; its traffic varies by about 15 percent through the year while its fires vary many-fold.")
    add_lead_para(
        doc,
        "Models.",
        "This page explains Model A and Model B in plain language, in four steps each, before showing any result. It then shows the error of Model A against the seasonal naive, the city mean, and the leave-one-city-out run; the overall SHAP values; the SHAP share for each city; the city groups on a map; and the groups on the first two principal components. The page says directly that Model A does not beat the seasonal naive and that no forecast is claimed.",
    )
    add_figure(doc, "dash_models", "dash_models.png", "Dashboard, Models page. The simple rule (same month last year) has the lowest error; fire history carries most of Model A.", width=5.8)
    add_lead_para(
        doc,
        "Sources.",
        f"The last page is the provenance page. A coverage chart shows the months each layer covers and marks 2021–2023 as the only years where all four overlap. Source cards describe each dataset and its filters. A table lists the Model B groups with their stability, and a graded list of limits separates major limits (fire detections are not PM2.5, nothing shows a cause, GBD is modelled) from moderate and minor ones. It also lists the {words(len(overlaps20))} pairs of overlapping circles.",
    )
    add_figure(doc, "dash_limits", "dash_limits.png", "Dashboard, Sources page. Coverage, sources, city groups, and stated limits.")
    add_para(
        doc,
        "What the dashboard does not do is also part of the result. Every dashboard view uses the 25 km circle; there is no control for 10 km or 50 km, and Sen intervals are not drawn. The radius sensitivity that this study was designed to expose is therefore shown in the report (Figure "
        + str(F["ranks"])
        + " and Section 6) and not interactively. A radius selector is the clearest next addition.",
    )

    # ------------------------------------------------------------------ 5
    add_heading_styled(doc, "5. Comparison with existing research", 1)
    add_para(
        doc,
        "A numerical match to published AOD or AQI scores is not possible. Those papers use different measured quantities. The comparison below is limited to the seasonal, city-order, and source questions that these files can actually speak to, and the gap is stated in each case.",
    )
    add_para(
        doc,
        f"Majeed et al. (2024) describe a post-monsoon “fifth season” in Lahore, from late October to mid-November, and connect it to regional fire activity together with weather and transport. Figure {F['seasonality']} agrees with the Lahore half of that statement: October and November are high-fire months inside 25 km of Lahore, and November is Multan’s highest month. The same figure limits the claim. Islamabad’s fire calendar peaks in May and June. Faisalabad’s peaks in December and February. A single national fire season would mis-state the VIIRS record. This study also cannot repeat Majeed’s ground-monitor or trajectory analysis, so the fires remain a contextual indicator. They are not identified here as the cause of the smog episode.",
    )
    add_para(
        doc,
        "Waris and Tariq (2024) reported mean AOD in Lahore more than twice the mean in Karachi over a long satellite record, using a coarse grid cell for each city. This project has no AOD field, so that ratio is not recomputed and their forecast metrics are not comparable. The fire counts show why a single city order should not be copied across definitions. At 25 km, Lahore’s mean detection count is about twice Karachi’s. At 10 km, Karachi ranks above Lahore. A sentence of the form “Lahore exceeds Karachi” is true for one radius and false for another, and in neither case is it an AOD result.",
    )
    add_para(
        doc,
        "Gupta et al. (2023) compared machine-learning models for an air-quality index. Their errors are on an AQI scale and cannot be placed next to an error measured in fire detections or in tonnes. The relevant methodological point from Phase 2 is the baseline rule. On the series that exist here, a straight-line trend does not beat a seasonal naive or a city mean, and the gradient-boosted Model A does not beat the seasonal naive either. That is consistent with checking simple baselines before trusting a more elaborate model, and it is not a replication of Gupta’s leaderboard.",
    )
    add_para(
        doc,
        f"Bajwa and Sheikh (2023) reviewed two decades of source-apportionment and inventory studies in Pakistan's cities and found that the reported share of road transport in urban air pollution ranges from below 5 percent to above 80 percent. They trace the spread to inconsistent reporting of pollutant species and to shares that ignore the different disease burden of each species, and they recommend that high-fidelity receptor studies be used to calibrate cheaper inventory estimates. The Climate TRACE road layer is an inventory of that cheaper kind, with very low stated confidence, so it cannot settle the share. What it does show is consistent with their caution. Vehicle-kilometres are nearly flat through the year while fire detections are strongly seasonal (Figure {F['fire_vs_road']}), and traffic carries more of Model A's SHAP weight than industry does, yet neither number is a source share of PM2.5. Reading an inventory or a model weight as an apportionment is exactly the error their review warns against.",
    )
    add_para(
        doc,
        "Iram et al. (2025) noted that health studies concentrate on Lahore and Karachi. The GBD extract used here is provincial, so it cannot repair that city-level gap. It does show that household and ambient risks have different provincial patterns, which a Lahore-only ambient study would miss, and Model B places Lahore and Karachi in a group of their own, apart from the other eighteen cities. Sabir et al. (2024) measured seasonal PM2.5 at twenty Faisalabad sites. Those site values are not in this bundle, so Faisalabad’s fire counts are not checked against them.",
    )

    # ------------------------------------------------------------------ 6
    add_heading_styled(doc, "6. Ablation studies", 1)
    add_para(
        doc,
        "Each ablation changes one component and records how many of the eight city ranks move, plus the Spearman correlation between the two rankings and the median absolute change in the Sen slope. The primary fire ranking uses nominal and high confidence, day and night, at the radius named in the row. The primary PM2.5 ranking uses positive tonnes from all sectors at 25 km, except the radius row, which compares fire ranks at 10 km and 50 km.",
    )
    abl_labels = {
        "drop_low_confidence": "Low-confidence fires removed versus kept",
        "drop_night_fires": "Night fires removed",
        "radius_10_vs_50": "10 km ranking versus 50 km ranking",
        "drop_agriculture_pm25": "Agricultural PM2.5 removed",
        "include_zero_pm25": "Zero-tonne rows added back",
    }
    abl_rows = [
        [abl_labels[name], int(row["cities_whose_rank_changes"]), num(row["spearman_between_rankings"], 2), num(row["median_abs_slope_change"], 3)]
        for name, row in ablation.iterrows()
    ]
    add_table(
        doc,
        "ablation",
        ["Change", "Cities whose rank number changes", "Spearman of the two rankings", "Median |slope| change"],
        abl_rows,
        "Ablation summary. A Spearman of 1 means the city order is unchanged even if a rank integer shifts because a city drops out of the list.",
    )
    add_figure(
        doc,
        "ablation",
        "fig6_ablation.png",
        "Number of cities whose rank number changes. The zero bars are results, not missing experiments: low-confidence filtering and zero-tonne rows do not move the ranking.",
    )
    low = ablation.loc["drop_low_confidence"]
    night = ablation.loc["drop_night_fires"]
    radius = ablation.loc["radius_10_vs_50"]
    add_para(
        doc,
        "Removing the 81,554 low-confidence detections "
        + ("does not change any city’s rank." if int(low["cities_whose_rank_changes"]) == 0 else f"changes {int(low['cities_whose_rank_changes'])} city ranks.")
        + f" The median absolute change in the Sen slope is about {num(low['median_abs_slope_change'], 3)} detections per year. The confidence filter matters for data quality and does not drive the city order.",
    )
    add_para(
        doc,
        f"Removing night detections changes {words(int(night['cities_whose_rank_changes']))} ranks at 25 km. Faisalabad moves from third to first, Lahore from first to second, Multan from fourth to third, and Islamabad from second to fourth. Islamabad’s high rank depends on night-time detections. A daytime-only extract would tell a different city story. Spearman between the two rankings remains {num(night['spearman_between_rankings'], 2)}, so the order is related but not the same.",
    )
    add_para(
        doc,
        f"The 10 km versus 50 km comparison moves {words(int(radius['cities_whose_rank_changes']))} of the eight rank numbers. Only Quetta is last in both. Spearman is {num(radius['spearman_between_rankings'], 2)}. This is the component the pipeline was built to expose: the city definition changes the conclusion. Section 4.1 gives the same result as a concordance test. The ablation and the concordance agree.",
    )
    add_para(
        doc,
        "Dropping agricultural PM2.5 leaves the order of the cities that still have positive tonnes unchanged (Spearman 1 on the shared cities). Peshawar has no positive non-agricultural PM2.5 inside 25 km, so it leaves the list, and Quetta’s rank integer moves from 8 to 7 only because the list is shorter. Agriculture is not what sorts these cities in the emissions file. Adding the zero-tonne rows back changes neither ranks nor slopes, which is the arithmetic result of adding zeros to a sum. The zero filter still matters as documentation: a zero row is an inactive asset-month, not a measured clean month.",
    )

    # ------------------------------------------------------------------ 7
    add_heading_styled(doc, "7. Results, limitations, and the research gap", 1)
    add_para(
        doc,
        "The Phase 2 gap was that city comparisons in the literature use incompatible spatial units, pollutants, and methods, and that a single ranking hides that sensitivity. On the data that could be assembled, the implementation answers the sensitivity half of that gap and does not answer the concentration half.",
    )
    add_para(
        doc,
        f"What the experiments support. Fire activity is seasonal, and the season is not shared. Lahore and Multan show the post-monsoon elevation described for the Punjab smog season. Islamabad, Faisalabad, and Quetta do not follow that calendar. City order by detection count is stable enough between 25 km and 50 km to be discussed (Spearman {num(concord('fires_full_period', 25, 50, 'spearman_rho'), 2)}) and is not stable between 10 km and 50 km (Spearman {num(concord('fires_full_period', 10, 50, 'spearman_rho'), 2)}). Night detections move Islamabad’s rank. Low-confidence detections do not. Modelled PM2.5 near the cities is mostly manufacturing, while the fire file is a vegetation-fire file, so the two sources are complementary context rather than two measures of one quantity. Across twenty cities, fires, industry, and traffic each put the cities in a different order, and traffic has a flat calendar where fires have a sharp one. Simple baselines are enough to show that a straight line is a weak description of either monthly series, and a gradient-boosted model with traffic and industry inputs still does not beat last year's value.",
    )
    no_fire_trend = "No city has a 25 km fire-count Sen interval that excludes zero, so a long-term rise or fall in burning is not claimed." if not fire_excl else f"Only {join_names(fire_excl)} have a 25 km fire-count Sen interval that excludes zero."
    add_para(
        doc,
        "What they do not support. "
        + no_fire_trend
        + " Slopes in Climate TRACE tonnes, including those whose intervals exclude zero, are slopes of a five-year emissions model. Provincial GBD rates were joined to city fire and emission intensity for 2021–2023. At province level the Spearman correlation is "
        + num(float(corr[(corr["level"] == "province") & (corr["x"] == "mean_monthly_fires")]["spearman_rho"].iloc[0]), 2)
        + " for fires and "
        + num(float(corr[(corr["level"] == "province") & (corr["x"] == "mean_monthly_pm25_tonnes")]["spearman_rho"].iloc[0]), 2)
        + " for PM2.5 tonnes, with five provinces. Four of the eight cities share Punjab’s single rate, and the GBD ambient-PM estimates are not independent of pollution models. Those correlations are reported only so the temptation to read them as a health effect is answered directly: they are not a city-level health result, and they are not used to validate the fire or emissions layers. SHAP weights and road inventories are associations and modelled activity; they are not source shares.",
    )
    add_para(
        doc,
        f"The research questions from Phase 2 therefore close as follows. Question 1, on pollutant levels and trends after harmonisation, is unanswered for PM2.5 concentrations. It is answered for fire counts, with the seasonal differences above and with no trend claim. Question 2, on sensitivity to the city definition, is answered for this measurable: the 10 km and 50 km rankings disagree, and in the twenty-city set the three layers disagree with each other. Question 3, on uncertainty from sparse monitors, satellite–ground disagreement, and the lockdown, is only partly touched. Quetta’s near-zero counts are a sparse-coverage case, Sheikhupura has no road series, and Model B's groups hold only about half their members under resampling. There is no ground series against which to score VIIRS, and the lockdown window cannot be isolated in the emissions files.",
    )
    add_para(
        doc,
        f"Question 4 asked whether a dashboard can show the sensitivity instead of hiding it. The answer is partial. The dashboard shows the uncertainty that comes from the data and the models: it can draw the overlapping 25 km circles and names the {words(len(overlaps20))} overlapping pairs, stores empty months as zero and says so, flags the shared Rawalpindi–Islamabad road area and the missing Sheikhupura series, shows that Model A loses to the seasonal naive, reports the stability of every city group, charts the mismatched coverage of the four sources, and labels every fire view as detections rather than PM2.5. It does not let the user change the radius, so the central sensitivity result, the change in city order between 10 km and 50 km, appears only in the static Figure {F['ranks']} and the ablations. Adding a radius control is the step that would close question 4.",
    )
    add_para(
        doc,
        "The remaining gap is the one Phase 2 put at the centre. A fair city comparison of air quality still needs a concentration series, ground or satellite, on a common grid, with meteorology and a boundary file. Until those are added, the honest product of this design is a reproducible account of how city order and season change with the definition of the city, and a refusal to treat fire counts, modelled tonnes, modelled traffic, or provincial death rates as if they were the same number.",
    )

    # ------------------------------------------------------------------ end
    add_heading_styled(doc, "Reproducibility", 1)
    add_para(
        doc,
        "The scripts live in the Implementation folder and run in this order. For the eight-city study: 01_preprocess.py (cleaning and provenance), 02_aggregate.py (radii and grid), 03_analysis.py (trends, ranks, baselines, ablations, health join), and 04_figures.py (the eight-city figures). For the twenty-city study and the dashboard: 07_roads.py (road layer), 08_cities20.py (twenty-city fires, industry, and the monthly map grid), 09_ml.py (Model A, SHAP, and Model B), 10_dashboard_data.py (the twenty-city figures; despite its name it draws figures and does not write dashboard data), 12_dashboard_data.py (the dashboard's data files), and 13_dashboard_screenshots.py (the screenshots in Section 4.5, using headless Microsoft Edge). 06_report.py writes this document and is run last, because it reads the outputs of every other script. The number 05 is not used. 11_addendum.py wrote an earlier addendum version of this document; its content is now part of 06_report.py, so it should not be run. Shared settings are in config.py and the twenty-city list is in cities20.py.",
    )
    add_para(
        doc,
        "Outputs are CSV tables, the figures embedded above, and the dashboard in Implementation/dashboard. Random splits were not used; Model A and Model B use a fixed random seed. Theil–Sen intervals use SciPy’s default 95% procedure. Package versions were those installed in the local Python environment; statsmodels was not available and was not added in order to force a SARIMA result.",
    )
    add_para(
        doc,
        "Sources. NASA Fire Information for Resource Management System, VIIRS SNPP active-fire product, collection 2. Climate TRACE, emissions version 5.12.0, country PAK, asset and road-transportation sectors, accessed as dynamic downloads dated 13 November 2026. Institute for Health Metrics and Evaluation, Global Burden of Disease Study 2023 Results, Seattle, 2024. Pakistan Bureau of Statistics, National Census Report 2023. Literature cited in Section 5: Majeed et al. (2024), Waris and Tariq (2024), Gupta et al. (2023), Iram et al. (2025), and Sabir et al. (2024), reviewed in Milestone 2; and Bajwa, A. U. and Sheikh, H. A. (2023), Road transport’s contribution to Pakistan’s air pollution in the urban environment, Air 1(4), 237–257, https://doi.org/10.3390/air1040018.",
    )

    doc.save(DOC_PATH)
    print(DOC_PATH, DOC_PATH.stat().st_size)


if __name__ == "__main__":
    main()
