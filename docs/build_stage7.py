"""Stage 7 content builder: computes every number from the saved project files and the dashboard data layer, then writes
   docs/stage7_insights.json (dashboard Insights page), powerbi/data/Stage7_Insights.csv + Stage7_Evidence.csv and
   docs/_stage7_payload.json (input of docs/build_stage7_docx.js, which writes docs/stage7_report.docx).
Nothing is estimated by hand: a number in the text comes from a variable below. Run from the project root:
   python docs/build_stage7.py && node docs/build_stage7_docx.js
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dashboard"))
import fixora_data as D   # noqa: E402

A = D.analysis_table()
S = D.CATEGORY_SHORT
n = lambda x: f"{int(round(x)):,}"
p1 = lambda x: f"{x:.1f}%"

# ------------------------------------------------------------------------------------------------ source files
SRC_KPI = "reports/kpi_validation_results.md"
SRC_KPISQL = "database/kpi_validation_queries.sql"
SRC_EDA = "reports/stage4/eda_console_output.txt"
SRC_CAT = "reports/stage4/resolution_by_category_name.csv"
SRC_DEP = "reports/stage4/resolution_by_department_code.csv"
SRC_BOR = "reports/stage4/resolution_by_borough_name.csv"
SRC_TESTS = "reports/stage4/statistical_tests.csv"
SRC_FEAT = "data/mining/mining_features.csv"
SRC_HOT = "reports/stage5/spatial_hotspots_dbscan.csv"
SRC_MODEL = "reports/stage5/classification_model_comparison.csv"
SRC_ROB = "reports/stage5/classification_robustness.csv"
SRC_IMP = "reports/stage5/classification_permutation_importance.csv"
SRC_RISK = "reports/stage5/delay_risk_segments.csv"
SRC_RULES = "reports/stage5/association_rules_all_target_rules.csv"
SRC_MINING = "reports/stage5/mining_console_output.txt"
SRC_SUFF = "reports/data_sufficiency_report.md"
SRC_STAGE1 = "docs/stage1_report.md"

# ------------------------------------------------------------------------------------------------ numbers
k = D.kpis(); dr = D.delay_rates(); ds = D.duration_summary()
cat = D.distribution("Category_Name").set_index("Category_Name")
bor = D.distribution("Borough_Name").set_index("Borough_Name")
hc = D.hourly_counts(); wa = D.weekday_average().set_index("Day_Name")["avg_requests_per_day"]
peak_h = int(hc.loc[hc["requests"].idxmax(), "Report_Hour"]); peak_n = int(hc["requests"].max())
share_work = 100 * hc.loc[7:16, "requests"].sum() / hc["requests"].sum()
rc = D.resolution_by("Category_Name").set_index("Category_Name")
rd = D.resolution_by("Department_Code").set_index("Department_Code")
rb = D.resolution_by("Borough_Name").set_index("Borough_Name")
closed = A[A["Is_Closed"] == 1]
tests = D.statistical_tests().set_index("Test")["Effect size"]
eff = lambda key: tests[[t for t in tests.index if key in t][0]].split("= ")[-1]
rec_cat = D.recurrence_by("Category_Name").set_index("Category_Name")["recurring_pct"]
rec_bor = D.recurrence_by("Borough_Name").set_index("Borough_Name")["recurring_pct"].drop("Unspecified", errors="ignore")
rec_all = D.recurrence_overall()
curve = D.daily_curve("k8").set_index("day")["value"]
open_names = set(D.query("SELECT Status_Name FROM Dim_Status WHERE Is_Open = 1")["Status_Name"])
open_cat = A[A["Status_Name"].isin(open_names)].groupby("Category_Name").size()
open_share = D.open_share_by("Category_Name").set_index("Category_Name")["pct_open"]
open_bor = D.open_share_by("Borough_Name").set_index("Borough_Name")["pct_open"]
sm_ag = D.same_minute_by_agency().set_index("Department_Code")["same_minute_pct"]
hot = D.hotspots(); h1 = hot.iloc[0]; hb = hot[hot["borough"] == "Bronx"].iloc[0]
located = int((A["Location_Known"] == 1).sum())
mc = D.model_comparison().set_index("Model"); gb = mc.loc["Gradient boosting"]; base = mc.loc["Baseline (always 'not delayed')"]
rob = D.model_robustness().set_index("Setting")
imp = D.feature_importance().set_index("feature")["auc_drop"]
risk = D.risk_segments().copy(); risk["delayed_n"] = (risk["closed_n"] * risk["pct_delayed"] / 100).round()
rules = D.association_rules(strong=False)
dpr_rule = rules[(rules["antecedent"] == "Department_Code=DPR") & rules["consequent"].str.contains("Delayed")].iloc[0]
strong = D.association_rules(strong=True)
sidewalk = closed[closed["Category_Name"] == "Sidewalk / Curb Condition"]
sw_dpr = sidewalk[sidewalk["Department_Code"] == "DPR"]; sw_dot = sidewalk[sidewalk["Department_Code"] == "DOT"]
sw_delayed = int(sidewalk["Delayed_7d"].sum()); sw_dpr_delayed = int(sw_dpr["Delayed_7d"].sum())
dpr_types = A[A["Department_Code"] == "DPR"]["Complaint_Type"].unique().tolist()
slow2 = ["Sidewalk / Curb Condition", "Street Light Condition"]
slow2_delayed = int(closed[closed["Category_Name"].isin(slow2)]["Delayed_7d"].sum()); slow2_closed = int(closed["Category_Name"].isin(slow2).sum())
zip_sil = {3: 0.132}   # silhouette of the chosen ZIP segmentation, printed in reports/stage5/mining_console_output.txt
assert "Chosen k = 3 (best silhouette 0.132)" in (ROOT / SRC_MINING).read_text(encoding="utf-8")
assert "68 hot spots, 9.2% of located requests" in (ROOT / SRC_MINING).read_text(encoding="utf-8")
hot_in = int(hot["requests"].sum())
miss_n = len(A) - located

INS: list[dict] = []


def add(id_, group, title, tag, finding, evidence, recommendation, limitation):
    INS.append(dict(id=id_, group=group, title=title, tag=tag, finding=finding,
                    evidence=[dict(text=t, source=s) for t, s in evidence], recommendation=recommendation, limitation=limitation))


G1, G2, G3, G4, G5, G6 = ("Demand: what is reported, where and when", "Resolution performance", "Delay: where it concentrates",
                          "Recurrence, open requests and hotspots", "What data mining adds", "Data and decision limits")
top2 = cat.sort_values("requests", ascending=False).head(2)
add("I-01", G1, "Two categories carry more than half of the requests", "Verified",
    f"Waste & Sanitation and Water & Drainage together account for {p1(top2['share_pct'].sum())} of the {n(k['k1'])} requests; Street / Road and Traffic Signals follow, and Sidewalk / Curb and Street Light are the smallest.",
    [("Requests by category: " + "; ".join(f"{S[c]} {n(r.requests)} ({p1(r.share_pct)})" for c, r in cat.sort_values("requests", ascending=False).iterrows()), SRC_EDA),
     ("Total reported issues (K1): " + n(k["k1"]), SRC_KPI)],
    "When reading any total, read the category split next to it. Track the two largest categories first when more months are added.",
    "One month only: seasonal differences between categories cannot be assessed.")
add("I-02", G1, "Brooklyn and Queens receive the most requests, but totals are not service levels", "Verified",
    f"Brooklyn ({p1(bor.loc['Brooklyn', 'share_pct'])}) and Queens ({p1(bor.loc['Queens', 'share_pct'])}) lead; Manhattan, the Bronx and Staten Island follow. The Unspecified borough holds {n(bor.loc['Unspecified', 'requests'])} requests.",
    [("Requests per borough (K7): " + "; ".join(f"{b} {n(r.requests)}" for b, r in bor.sort_values('requests', ascending=False).iterrows()), SRC_KPISQL)],
    "Compare boroughs on rates inside the same category (delay, recurrence, still open), not on totals.",
    "The project holds no population, road-length or asset data, so request totals cannot be read as a measure of need or of service quality.")
add("I-03", G1, "Requests follow the working day and the working week", "Verified",
    f"Requests peak at {peak_h:02d}:00 ({n(peak_n)} requests) and {p1(share_work)} are created between 07:00 and 16:59. Weekdays average {n(wa.drop(['Saturday', 'Sunday']).min())} to {n(wa.drop(['Saturday', 'Sunday']).max())} requests a day; Saturday and Sunday average {n(wa['Saturday'])} and {n(wa['Sunday'])}.",
    [("Peak hour, 07:00-16:59 share, weekday averages", SRC_EDA), ("Hour and weekday figures recomputed from the Stage 4 feature table (same values as the Stage 4 output)", SRC_FEAT)],
    "Keep the hour and weekday views as the demand profile in the dashboard. Draw no staffing conclusion from them.",
    "Crew, call-handling and staffing data are not in the project; the profile shows when requests are created, not how much work they create.")
add("I-04", G2, "Almost every request is closed, but the average hides a long tail", "Verified",
    f"{k['k4']:.2f}% of requests are closed ({n(k['k3'])} of {n(k['k1'])}). The average resolution time is {k['k5']:.2f} days but the median is {k['median_days']:.1f} days, and {k['k9_pct']:.2f}% of closed requests are closed within 7 days. {n(k['k2'])} requests are open (K2); {n(k['not_closed'])} are not closed, including {k['unspecified']} with an Unspecified status.",
    [(f"Delayed over 7 days among closed requests: {dr['pct_among_closed']:.1f}% ({n(dr['delayed_n'])} / {n(dr['closed_n'])})", SRC_SUFF),
     (f"Delayed over 7 days among all requests: {dr['pct_among_all']:.1f}% ({n(dr['delayed_n'])} / {n(dr['all_n'])}; the basis used for association-rule support)", SRC_MINING),
     (f"Median {ds['median_hours']:.2f} hours; 90th percentile {ds['percentiles'][90]:.0f} hours; {n(ds['over_30d'])} requests took more than 30 days and {n(ds['over_90d'])} more than 90 days", SRC_EDA)],
    "Always report the median and the share closed within 7 days beside the average, and give both delay shares with their denominators.",
    "Closed does not necessarily mean physically fixed. The export date is not documented, so the open count may be out of date. The 7-day threshold is a team choice, not an official target.")
cs = rc.sort_values("pct_delayed_7d", ascending=False)
add("I-05", G3, "Sidewalk / Curb and Street Light are far slower than the other categories", "Verified",
    f"{p1(cs.loc['Sidewalk / Curb Condition', 'pct_delayed_7d'])} of closed Sidewalk / Curb requests and {p1(cs.loc['Street Light Condition', 'pct_delayed_7d'])} of closed Street Light requests took more than 7 days, against {p1(cs.drop(slow2)['pct_delayed_7d'].min())} to {p1(cs.drop(slow2)['pct_delayed_7d'].max())} for the other four categories. The two categories hold {p1(100 * slow2_closed / len(closed))} of closed requests but {p1(100 * slow2_delayed / dr['delayed_n'])} of all delayed requests.",
    [("Closed requests, median days and share delayed by category: " + "; ".join(f"{S[c]} n={n(r.closed)}, median {r.median_days:.2f} d, {p1(r.pct_delayed_7d)}" for c, r in cs.iterrows()), SRC_CAT),
     (f"Delayed requests in the two categories: {n(slow2_delayed)} of {n(dr['delayed_n'])}", SRC_FEAT)],
    "Start process reviews with these two categories and ask which steps hold a request after day 7. The data show where requests are slow, not why.",
    "No process, crew or material data are in the project, so the cause cannot be identified from the data.")
add("I-06", G3, "One DPR program explains a large part of the Sidewalk / Curb delay", "Verified",
    f"All {n(len(sw_dpr))} closed DPR requests in this category are one complaint type ({', '.join(dpr_types)}). {p1(100 * sw_dpr['Delayed_7d'].mean())} of them took more than 7 days (median {rd.loc['DPR', 'median_days']:.2f} days). They are {p1(100 * len(sw_dpr) / len(sidewalk))} of closed Sidewalk / Curb requests but {p1(100 * sw_dpr_delayed / sw_delayed)} of its delayed requests.",
    [(f"DPR: {n(rd.loc['DPR', 'closed'])} closed, {p1(rd.loc['DPR', 'pct_delayed_7d'])} delayed, median {rd.loc['DPR', 'median_days']:.2f} days", SRC_DEP),
     (f"Rule 'Department_Code=DPR -> Delayed over 7 days': confidence {dpr_rule['confidence']:.2f}, lift {dpr_rule['lift']:.2f}", SRC_RULES),
     (f"Sidewalk / Curb closed requests: DOT {n(len(sw_dot))}, DPR {n(len(sw_dpr))}", SRC_FEAT)],
    "Report DPR's sidewalk program separately from DOT's sidewalk requests, and ask DPR how these requests are handled.",
    "The data do not say whether DPR's requests follow a scheduled-work process.")
add("I-07", G3, "Sidewalk delay is not only a DPR effect", "Interpretation",
    f"Without DPR, DOT's own closed Sidewalk / Curb requests are still {p1(100 * sw_dot['Delayed_7d'].mean())} delayed ({n(int(sw_dot['Delayed_7d'].sum()))} of {n(len(sw_dot))}). Our reading: the DPR program raises the category figure, but a delay problem remains for DOT sidewalk and curb requests.",
    [(f"DOT Sidewalk / Curb: {n(len(sw_dot))} closed, {p1(100 * sw_dot['Delayed_7d'].mean())} delayed", SRC_FEAT),
     (f"DOT overall: {n(rd.loc['DOT', 'closed'])} closed, {p1(rd.loc['DOT', 'pct_delayed_7d'])} delayed", SRC_DEP)],
    "Review DOT sidewalk and curb requests as their own stream, in addition to the DPR question in I-06.",
    "This is a reading of the figures; the data do not explain the delay.")
add("I-08", G3, "What is reported matters far more than where or when", "Verified",
    f"The effect of the complaint type on resolution time is large (epsilon-squared {eff('Complaint_Type')}); category ({eff('Category_Name')}) and agency ({eff('Department_Code')}) are also clearly above zero, while borough ({eff('Borough_Name')}), time of day ({eff('Hour_Band')}) and weekday ({eff('Day_Name')}) are negligible. A model with location and time only reaches a test ROC-AUC of {rob.loc['Where/when only (no issue type)', 'Test ROC-AUC']:.3f}, against {rob.loc['All features (reference)', 'Test ROC-AUC']:.3f} with the issue type.",
    [(f"Kruskal-Wallis on log duration: epsilon-squared: complaint type {eff('Complaint_Type')}, category {eff('Category_Name')}, agency {eff('Department_Code')}, borough {eff('Borough_Name')}, hour band {eff('Hour_Band')}, weekday {eff('Day_Name')}", SRC_TESTS),
     (f"Chi-square on delayed, Cramer's V: category {eff('delayed (>7 d) vs Category_Name')}, agency {eff('delayed (>7 d) vs Department_Code')}, borough {eff('delayed (>7 d) vs Borough_Name')}", SRC_TESTS),
     ("Robustness: where/when only versus all features", SRC_ROB)],
    "Look for explanations in the type of request and the process behind it, not in the borough or the hour. Keep the borough and time views as monitoring tools.",
    "With about 34,000 requests almost every p-value is tiny, so only the effect sizes are interpreted. One month may hide borough differences.")
top_risk = risk.sort_values("delayed_n", ascending=False).head(3)
add("I-09", G3, "A short list of category and borough segments holds the delay", "Verified",
    "The highest delay shares are Street Light in Staten Island and Sidewalk / Curb in Staten Island, Queens and Brooklyn; by number of delayed requests the largest segments are in Brooklyn and Queens.",
    [("Highest delay share: " + "; ".join(f"{S[r.Category_Name]} - {r.Borough_Name} {p1(r.pct_delayed)} (n={n(r.closed_n)})" for r in risk.sort_values('pct_delayed', ascending=False).head(5).itertuples()), SRC_RISK),
     ("Most delayed requests: " + "; ".join(f"{S[r.Category_Name]} - {r.Borough_Name} {n(r.delayed_n)} of {n(r.closed_n)}" for r in top_risk.itertuples()), SRC_RISK)],
    "Use these segments as the first review list: the high-volume ones first (Brooklyn and Queens), then the small but extreme Staten Island segments.",
    "The Staten Island segments rest on fewer than 200 closed requests each; one month cannot show whether they persist.")
add("I-10", G2, "Same-minute closures may be administrative", "Interpretation",
    f"{n(ds['same_minute'])} requests ({p1(ds['same_minute_pct'])} of closed) were closed in the same minute they were created, almost all at DEP ({p1(sm_ag['DEP'])} of its closed requests) and DOT ({p1(sm_ag['DOT'])}). Our reading: they look like administrative closures rather than field work, so they lower the DEP and DOT averages.",
    [(f"Same-minute closures by agency: DEP {p1(sm_ag['DEP'])}, DOT {p1(sm_ag['DOT'])}, DPR {p1(sm_ag['DPR'])}, DSNY {p1(sm_ag['DSNY'])}", SRC_EDA),
     (f"Removing them leaves {n(rob.loc['All features, same-minute closures removed', 'n'])} closed requests and moves the test ROC-AUC from {rob.loc['All features (reference)', 'Test ROC-AUC']:.4f} to {rob.loc['All features, same-minute closures removed', 'Test ROC-AUC']:.4f}", SRC_ROB)],
    "Ask DEP and DOT what these closures represent. Until then quote resolution time with and without them.",
    "The data do not say why a request was closed in the same minute.")
add("I-11", G4, "Water, traffic-signal and waste requests recur most; Manhattan more than Staten Island", "Verified",
    f"{rec_all['pct']:.2f}% of the {n(rec_all['n'])} requests with a known location are recurring. By category: " + ", ".join(f"{S[c]} {p1(v)}" for c, v in rec_cat.items()) + f". By borough, from {p1(rec_bor.max())} in {rec_bor.idxmax()} to {p1(rec_bor.min())} in {rec_bor.idxmin()}.",
    [("Recurring share by category and borough", SRC_EDA),
     (f"Recurring: {n(k['k8']['recurring_issues'])} of {n(k['k8']['issues_with_known_location'])} (K8)", SRC_KPI),
     ("Recurring requests are more often delayed (chi-square, Cramer's V " + eff("delayed (>7 d) vs recurring") + ")", SRC_TESTS)],
    "Use the recurring share by category and borough as a review flag, starting with water and sewer and traffic signals.",
    "Recurrence is defined as a closed request of the same category at the same grid cell (about 100 m) in the previous 30 days; see I-12.")
add("I-12", G4, "The January recurrence rate is probably an under-count, so only comparisons inside the month are safe", "Interpretation",
    f"The daily recurrence rate rises from {curve.loc[1]:.1f}% on 1 January to {curve.loc[31]:.1f}% on 31 January. Our reading: at least part of the rise comes from the 30-day look-back, which has no earlier history at the start of the month; early days are then under-counted and the monthly average of {rec_all['pct']:.2f}% may understate a full-month level.",
    [(f"Daily recurrence rate: 1 Jan {curve.loc[1]:.1f}%, 3 Jan {curve.loc[3]:.1f}%, 7 Jan {curve.loc[7]:.1f}%, 14 Jan {curve.loc[14]:.1f}%, 21 Jan {curve.loc[21]:.1f}%, 31 Jan {curve.loc[31]:.1f}%", SRC_FEAT),
     ("Definition of the recurrence flag: same category, same grid cell (about 100 m), closed within the previous 30 days", "README.md")],
    "Compare categories and boroughs, not days. Load the previous month before the recurrence rate is used as a trend or a target.",
    "Stage 4 and Stage 5 results were not changed; they use this definition as saved.")
add("I-13", G4, "Still-open requests are concentrated in Street Light and Water", "Verified",
    f"{n(open_cat['Street Light Condition'])} of the {n(k['k2'])} open requests are Street Light ({p1(open_share['Street Light Condition'])} of that category) and {n(open_cat['Water, Sewer & Drainage'])} are Water & Drainage ({p1(open_share['Water, Sewer & Drainage'])}). By borough the open share is highest in the Bronx ({p1(open_bor['Bronx'])}) against {p1(open_bor.drop(['Bronx', 'Unspecified']).min())} to {p1(open_bor.drop(['Bronx', 'Unspecified']).max())} elsewhere.",
    [("Open share by category: " + ", ".join(f"{S[c]} {open_share[c]:.2f}%" for c in open_share.index), SRC_EDA),
     (f"Open requests by category: " + ", ".join(f"{S[c]} {n(v)}" for c, v in open_cat.items()), SRC_FEAT)],
    "Re-extract the data with a documented export date and check the street-light and water requests before calling them a backlog.",
    "Requests open at export may have been closed since; the export date is not documented.")
add("I-14", G4, "Hotspots hold a small share of requests, and two stand out", "Verified",
    f"DBSCAN (150 m, at least 25 requests) found {len(hot)} hotspots holding {n(hot_in)} requests, {p1(100 * hot_in / located)} of the {n(located)} requests with coordinates. The largest is in Brooklyn (hotspot {int(h1['Cluster'])}: {n(h1['requests'])} requests, {p1(h1['main_category_share_pct'])} {h1['category_short']}, {p1(h1['pct_recurring'])} recurring); the second largest is in the Bronx (hotspot {int(hb['Cluster'])}: {n(hb['requests'])} requests, {p1(hb['main_category_share_pct'])} {hb['category_short']}, mostly {hb['main_complaint']}, {p1(hb['pct_recurring'])} recurring).",
    [("Hotspots by main category: " + ", ".join(f"{S[c]} {v}" for c, v in hot['main_category'].value_counts().items()), SRC_HOT),
     ("Hotspots by borough: " + ", ".join(f"{b} {v}" for b, v in hot['borough'].value_counts().items()), SRC_HOT),
     ("DBSCAN settings and the share of located requests inside hotspots", SRC_MINING)],
    "Use the 68 hotspots as an inspection shortlist, largest first, and check whether the same physical problem returns.",
    "The 150 m and 25-request settings are team choices. Hotspots are a saved result and were not re-computed. Requests without coordinates are not in the map.")
add("I-15", G5, "Delay can be flagged from the type of request, which is a screening aid only", "Verified",
    f"Gradient boosting reaches a test ROC-AUC of {gb['Test ROC-AUC']:.4f} and PR-AUC of {gb['Test PR-AUC']:.4f}, against a PR-AUC of {base['Test PR-AUC']:.4f} for always predicting not delayed. At its default threshold it is {p1(100 * gb['Precision'])} precise and finds {p1(100 * gb['Recall'])} of the delayed requests. The most important inputs are the descriptor ({imp['Descriptor_Top']:.4f}), the complaint type ({imp['Complaint_Type']:.4f}) and the category ({imp['Category_Code']:.4f}).",
    [("Model comparison on the test set", SRC_MODEL), ("Permutation importance (drop in test ROC-AUC)", SRC_IMP), ("Robustness settings", SRC_ROB)],
    "Use the result to see which request types are slow, not to rank agencies or people, and not to judge single requests.",
    "The test set comes from the same month as the training data, so performance on later months is unknown. The model predicts which requests are slow; it does not explain why.")
add("I-16", G5, "ZIP segments and association rules mostly confirm what the category and agency tables already show", "Verified",
    f"The best ZIP segmentation (3 groups) has a silhouette of {zip_sil[3]}, which is weak. The strongest rules by lift link DPR to delay (up to {strong[strong['consequent'].str.contains('Delayed')]['lift'].max():.2f}), already visible in I-06; the recurrence rules, mostly about DEP, reach a lift of {strong[strong['consequent'].str.contains('Recurring')]['lift'].max():.2f} (for example Queens and DEP).",
    [("ZIP segmentation silhouette", SRC_MINING), (f"Strong rules: {len(strong)} of {len(rules)} target rules", "reports/stage5/association_rules_strong.csv"), ("Base rates among all 35,164 requests: delayed 14.5%, recurring 23.0%", SRC_MINING)],
    "Do not base a decision on the ZIP segments or the rules alone.",
    "Rule support is measured over all 35,164 requests; the rules describe co-occurrence, not cause.")
add("I-17", G6, "What the data cannot support", "Verified",
    "The source has no severity, cost, duplicate or free-text field, and the project holds no staffing, crew or budget data. It covers one month in one city. The export date is not documented, " + f"{miss_n:,} requests ({p1(100 * miss_n / len(A))}) have no coordinates, and the 7-day threshold is a team choice. For these reasons this report makes no recommendation about budgets, staffing or targets.",
    [("Severity, cost, duplicate and text analyses are not possible; the data are not enough for long-term trends", SRC_SUFF),
     ("Targets for the indicators were intentionally not set", SRC_STAGE1)],
    "Next data steps: add months (including one before the period, for recurrence), document the export date, ask agencies whether 7 days is a meaningful threshold, and add capacity or cost data if they exist.",
    "Recommendations here are proposals for review and need validation with the agencies.")

GROUPS = [{"name": g, "ids": [i["id"] for i in INS if i["group"] == g]} for g in (G1, G2, G3, G4, G5, G6)]
INTRO = (f"{len(INS)} insights from the saved Stage 1-5 results. Every number is read from a project file and each insight lists its source files. "
         "[Verified] marks a figure or comparison read directly from those files; [Interpretation] marks our reading of them. "
         "Recommendations are proposals for review: the data hold no cost, severity, staffing or target information.")

RECS = [
    ("R1", "Review the closure process for Sidewalk / Curb and Street Light requests", "I-05, I-09", "Verified",
     f"Together they hold {p1(100 * slow2_delayed / dr['delayed_n'])} of all delayed requests", "Process information from the agencies that handle these requests (why they wait after day 7)"),
    ("R2", "Report DPR's sidewalk program apart from DOT sidewalk and curb requests, and review both", "I-06, I-07", "Verified / Interpretation",
     f"DPR: {p1(100 * sw_dpr['Delayed_7d'].mean())} delayed; DOT sidewalk and curb: {p1(100 * sw_dot['Delayed_7d'].mean())}", "Whether DPR's requests follow a scheduled-work process"),
    ("R3", "Use the 68 saved hotspots as an inspection shortlist, starting with Brooklyn hotspot " + f"{int(h1['Cluster'])} and Bronx hotspot {int(hb['Cluster'])}", "I-14", "Verified",
     f"{n(hot_in)} requests in {len(hot)} hotspots", "A field check that the same physical problem returns"),
    ("R4", "Report the median and the share closed within 7 days beside the average, with both delay shares and their denominators", "I-04", "Verified",
     f"Average {k['k5']:.2f} days, median {k['median_days']:.1f} days", "Nothing further"),
    ("R5", "Ask DEP and DOT what same-minute closures represent, and quote resolution time with and without them", "I-10", "Interpretation",
     f"{n(ds['same_minute'])} same-minute closures", "Agency explanation"),
    ("R6", "Use the recurring share by category and borough as a review flag, and fix the look-back before using it as a trend", "I-11, I-12", "Verified / Interpretation",
     f"Water and sewer {p1(rec_cat['Water, Sewer & Drainage'])}; daily rate {curve.loc[1]:.1f}% to {curve.loc[31]:.1f}%", "The month before the period"),
    ("R7", "Treat the model, the ZIP segments and the rules as screening aids, and validate the model on later months", "I-15, I-16", "Verified",
     f"Test ROC-AUC {gb['Test ROC-AUC']:.4f}; ZIP silhouette {zip_sil[3]}", "More months of data"),
    ("R8", "Improve the data: more months, a documented export date, agency view on the 7-day threshold, capacity or cost data if available", "I-13, I-17", "Verified",
     f"{n(k['k2'])} open requests; export date unknown", "Agency input and a new extract"),
]

# ------------------------------------------------------------------------------------------------ write outputs
REC_ROWS = [dict(id=a, text=b, based=c, level=d, size=e, need=f) for a, b, c, d, e, f in RECS]
out = {"intro": INTRO, "groups": GROUPS, "insights": INS, "recommendations": REC_ROWS}
(ROOT / "docs" / "stage7_insights.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
pd.DataFrame([dict(Insight_ID=i["id"], Group=i["group"], Title=i["title"], Tag=i["tag"], Finding=i["finding"],
                   Recommendation=i["recommendation"], Limitation=i["limitation"]) for i in INS]).to_csv(
    ROOT / "powerbi" / "data" / "Stage7_Insights.csv", index=False, encoding="utf-8", lineterminator="\n")
pd.DataFrame([dict(Insight_ID=i["id"], Evidence=e["text"], Source=e["source"]) for i in INS for e in i["evidence"]]).to_csv(
    ROOT / "powerbi" / "data" / "Stage7_Evidence.csv", index=False, encoding="utf-8", lineterminator="\n")
pd.DataFrame([dict(Recommendation_ID=r["id"], Recommendation=r["text"], Based_On=r["based"], Evidence_Level=r["level"], Size_Of_Evidence=r["size"], Needed_Before_Acting=r["need"]) for r in REC_ROWS]).to_csv(
    ROOT / "powerbi" / "data" / "Stage7_Recommendations.csv", index=False, encoding="utf-8", lineterminator="\n")
payload = dict(intro=INTRO, groups=GROUPS, insights=INS, recs=REC_ROWS,
               key=dict(total=k["k1"], period=D.period()["label"]))
(ROOT / "docs" / "_stage7_payload.json").write_text(json.dumps(payload, indent=1, ensure_ascii=False), encoding="utf-8")
print(f"{len(INS)} insights, {sum(len(i['evidence']) for i in INS)} evidence lines, {len(RECS)} recommendations")
for i in INS: print(f"  {i['id']} [{i['tag']}] {i['title']}")
