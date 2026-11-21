"""Addendum to the Milestone 3 Word report for the 20-city upgrade."""

from docx import Document
from docx.shared import Inches, Pt, RGBColor

from config import FIG, OUT, PROJECT

DOC = PROJECT / "24I-6034_HamzaFaheem_DS-B_Milestone3.docx"
MARKER = "Addendum. Twenty cities, road transport, and two further analyses"


def add_para(doc, text, *, italic=False, size=11):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.italic = italic
    run.font.size = Pt(size)
    run.font.name = "Calibri"
    run.font.color.rgb = RGBColor(0x1C, 0x1C, 0x1C)
    p.paragraph_format.space_after = Pt(8)
    return p


def add_figure(doc, filename, caption):
    doc.add_picture(str(FIG / filename), width=Inches(6.3))
    add_para(doc, caption, italic=True, size=10)


def main():
    doc = Document(DOC)
    if any(p.text.startswith(MARKER) for p in doc.paragraphs):
        print("addendum already present")
        return
    import pandas as pd

    scores = pd.read_csv(OUT / "ml_scores.csv")
    shap = pd.read_csv(OUT / "ml_shap_overall.csv")
    clusters = pd.read_csv(OUT / "ml_clusters.csv")
    gbm = scores[(scores["split"] == "time_holdout_2024_2025") & (scores["model"] == "gradient_boosting")].iloc[0]
    naive = scores[(scores["split"] == "time_holdout_2024_2025") & (scores["model"] == "seasonal_naive")].iloc[0]
    mean = scores[(scores["split"] == "time_holdout_2024_2025") & (scores["model"] == "city_mean")].iloc[0]
    loo = scores[scores["split"].str.startswith("leave")].iloc[0]
    shap_map = shap.set_index("group")["mean_abs_shap"]
    k = int(clusters["k"].iloc[0])
    sil = float(clusters["silhouette"].iloc[0])

    def members(cluster_id):
        names = clusters.loc[clusters["cluster"] == cluster_id, "city"].tolist()
        return ", ".join(names)

    doc.add_heading(MARKER, level=1)
    add_para(
        doc,
        "This addendum extends the eight-city study. It does not replace the earlier tables. Two files were added to the analysis: Climate TRACE v5.12.0 road transportation for Pakistan (monthly, 2021–2025; PM2.5, NOx, black carbon, and CO; PM10 was requested and was not in the download) and a twenty-city working set. There is still no PM2.5 concentration grid, so the new model predicts fire detections, not pollution and not deaths.",
    )
    add_para(
        doc,
        "The twenty cities are Karachi, Lahore, Faisalabad, Rawalpindi, Gujranwala, Peshawar, Multan, Hyderabad, Islamabad, Quetta, Bahawalpur, Sargodha, Sialkot, Larkana, Sheikhupura, Rahim Yar Khan, Jhang, Dera Ghazi Khan, Gujrat, and Kasur. Populations for the ten million-plus cities are the city figures in the Pakistan Bureau of Statistics National Census Report 2023. Road rows are functional urban areas and have no usable coordinates, so they are joined by name rather than by the 25 km circle. Sheikhupura has no urban area of that name in the download and is left unmatched. Rawalpindi and Islamabad are a single road urban area, Rawalpindi [Islamabad] Urban Area, and both are flagged so the traffic series is not read as two independent counts. Every road confidence field is very low or low.",
    )
    add_para(
        doc,
        "Figure 8 compares the mean seasonal profile. Fire detections inside 25 km peak in May and are also high in October and November, and they fall close to zero in summer. Mean road vehicle-kilometres stay high in every month, on the order of 460 to 530 million, with a lower February and a higher December. The road axis in the figure starts at zero so that this small relative swing is not exaggerated. The two calendars are not the same. That is the concrete version, on these files, of the disagreement between a fire-season account and a traffic account: they describe different monthly shapes, and this study does not assign either one as the cause of smog.",
    )
    add_figure(
        doc,
        "fig8_fire_vs_road_season.png",
        "Figure 8. Mean monthly VIIRS detections inside 25 km of the twenty cities, and mean Climate TRACE vehicle-kilometres for the matched urban areas. Road activity is high all year. Fire detections are not.",
    )
    add_figure(
        doc,
        "fig9_vehicle_km_rank.png",
        "Figure 9. Mean monthly vehicle-kilometres, 2021–2025. Rawalpindi and Islamabad share one urban area, so they have the same bar. Confidence on these estimates is very low or low.",
    )
    add_para(
        doc,
        f"A gradient-boosted model predicts monthly fire counts from the calendar month, the previous month's count, the count in the same month a year earlier, industrial PM2.5 tonnes inside 25 km, road vehicle-kilometres, and road NOx. Training ends in 2023. On 2024–2025 the mean absolute error is {gbm['mae']:.2f} detections, against {naive['mae']:.2f} for the seasonal naive and {mean['mae']:.2f} for the city mean. Leaving each city out of training and then scoring 2024–2025 gives {loo['mae']:.2f}. The gradient-boosted model does not beat the seasonal naive, so no forecast claim is made. Mean absolute SHAP on the fitted model is {shap_map['fire_history']:.1f} for fire history, {shap_map['traffic']:.1f} for traffic, {shap_map['industry']:.1f} for industry, and {shap_map['season']:.1f} for the month number. The same-month-last-year term sits inside fire history, so the seasonal cycle is mostly there rather than in the month number. Traffic is associated with the prediction more than industrial tonnes are. Neither association is a cause, and neither is a share of PM2.5.",
    )
    add_figure(
        doc,
        "fig10_shap.png",
        "Figure 10. Mean absolute SHAP by input group for the fire-count model. Fire history dominates. Traffic exceeds industry. These are associations inside the model.",
    )
    add_para(
        doc,
        f"The second analysis gives each city its 12-month fire cycle, its 12-month vehicle-kilometre cycle, and its mean industrial PM2.5, then groups the cities with hierarchical clustering after standardizing. Three groups had the highest silhouette ({sil:.2f}), which is a modest separation. Group 1 is {members(1)}. Group 2 is {members(2)}. The remaining clustered cities are group 0. Sheikhupura is not clustered because it has no road series. Repeating the clustering on random 80 percent subsets, a city keeps about half of its original neighbours, so the groups are a description of this sample and not a stable typology. They do put Karachi and Lahore together and leave the other large cities in a broader group, which is a partial answer to the literature's concentration on those two cities: on these three profiles, most of the twenty do not resemble that pair.",
    )
    add_figure(
        doc,
        "fig11_clusters.png",
        "Figure 11. The three groups drawn at city centroids. Group 1 is Karachi and Lahore. Group 2 is Jhang and Rahim Yar Khan. Group 0 is the broader set. Sheikhupura is named and not coloured.",
    )
    add_para(
        doc,
        "The interactive dashboard is in Implementation/dashboard. The front page is a map of Pakistan with the monthly 0.25 degree VIIRS grid from January 2016 through December 2025, a month slider, Climate TRACE industrial sources and province borders. It is titled as fire detections. Later pages cover fire detections by city, industrial emissions with provincial GBD death rates, road activity, the two models with their hold-out errors, SHAP values and city groups, and a sources and limits page. The data files are written as scripts by 12_dashboard_data.py, so index.html opens directly without a web server.",
    )
    doc.save(DOC)
    print("updated", DOC)


if __name__ == "__main__":
    main()
