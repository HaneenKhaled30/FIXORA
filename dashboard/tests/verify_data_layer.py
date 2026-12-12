"""Verification of the FIXORA data layer against the results saved in Stages 1-5.

Run from the project root:   python dashboard/tests/verify_data_layer.py
It needs only pandas and numpy (no Streamlit or Plotly). It reads the project files, compares the data layer's
output with the saved results, and writes dashboard/tests/verification_results.md.
Exit code 0 = every check passed.
"""
from __future__ import annotations

import hashlib
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import fixora_data as D          # noqa: E402
from sources import SOURCES      # noqa: E402

RESULTS: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    RESULTS.append((name, bool(ok), detail))
    print(("PASS  " if ok else "FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))


def same_frames(a: pd.DataFrame, b: pd.DataFrame, tol=0.011) -> tuple[bool, str]:
    if list(a.columns) != list(b.columns):
        return False, f"columns {list(a.columns)} vs {list(b.columns)}"
    if len(a) != len(b):
        return False, f"rows {len(a)} vs {len(b)}"
    for c in a.columns:
        if pd.api.types.is_numeric_dtype(a[c]) and pd.api.types.is_numeric_dtype(b[c]):
            if not np.allclose(a[c].to_numpy(float), b[c].to_numpy(float), atol=tol, equal_nan=True):
                return False, f"column {c} differs"
        else:
            if not (a[c].astype(str).to_numpy() == b[c].astype(str).to_numpy()).all():
                return False, f"column {c} differs"
    return True, ""


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# ------------------------------------------------------------------ 0. read-only guarantee and sources
db_hash_before = sha(D.DB_PATH)
missing = [f for s in SOURCES.values() for f in s["files"] if not (D.ROOT / f).exists()]
pending = [m for m in missing if m == "docs/stage7_report.docx"]      # created in Stage 7
check("All source files listed in the registry exist (except the Stage 7 report, not written yet)",
      set(missing) <= set(pending), str(set(missing) - set(pending)))

# ------------------------------------------------------------------ 1. K1-K10, full month
k = D.kpis()
saved_raw = pd.read_csv(D.ROOT / "reports" / "kpi_validation_results.csv").set_index("kpi_query")["result"]
# saved format: "<column names> | <values>"; scalar KPIs have a single value after the bar
saved = saved_raw.map(lambda v: v.split("|")[-1].strip())
check("K1 total = 35,164 (saved KPI results)", k["k1"] == 35164 == int(float(saved["K1_total_reported_issues"])))
check("K2 open = 797", k["k2"] == 797 == int(float(saved["K2_open_issues"])))
check("K3 resolved = 34,366", k["k3"] == 34366 == int(float(saved["K3_resolved_issues"])))
check("K4 resolution rate = 97.73", k["k4"] == 97.73 == float(saved["K4_issue_resolution_rate_pct"]))
check("K5 average resolution = 7.86 days", k["k5"] == 7.86 == float(saved["K5_avg_resolution_time_days"]))
check("K8 recurring rate = 24.46 (33,130 known locations)", k["k8_pct"] == 24.46 and k["k8"]["issues_with_known_location"] == 33130)
check("K9 resolved within 7 days = 85.19", k["k9_pct"] == 85.19 == float(saved["K9_resolved_within_7_days_pct"].split(",")[-1]))
check("Not closed = 798 including 1 Unspecified (decision D20)", k["not_closed"] == 798 and k["unspecified"] == 1)
check("Median resolution time shows as 1.1 days (decision D8)", round(k["median_days"], 1) == 1.1, str(k["median_days"]))
check("K6 has 6 categories, K7 has 6 boroughs, K10 has 4 agencies",
      len(k["k6"]) == 6 and len(k["k7"]) == 6 and len(k["k10"]) == 4)

s4_dep = pd.read_csv(D.S4 / "resolution_by_department_code.csv").set_index("Department_Code")
k10 = k["k10"].set_index("department_code")
check("K10 average days per agency equal the Stage 4 table", all(abs(k10.loc[d, "avg_resolution_days"] - s4_dep.loc[d, "mean_days"]) < 0.011 for d in s4_dep.index))
s4_cat = pd.read_csv(D.S4 / "resolution_by_category_name.csv").set_index("Category_Name")
k6 = k["k6"].set_index("category_name")
check("K6 average days per category equal the Stage 4 table", all(abs(k6.loc[c, "avg_resolution_days"] - s4_cat.loc[c, "mean_days"]) < 0.011 for c in s4_cat.index))
olap03a = pd.read_csv(D.OLAP_DIR / "OLAP_03a_rollup_location_borough_zip_city.csv")
bo = olap03a[olap03a["Borough_Name"] != "ALL"].set_index("Borough_Name")["requests"]
k7 = k["k7"].set_index("borough_name")["issues"]
check("K7 issues per borough equal the saved OLAP roll-up", all(int(k7[b]) == int(bo[b]) for b in bo.index))

# ------------------------------------------------------------------ 2. delay shares kept side by side (D20)
dr = D.delay_rates()
check("Delay among closed = 14.8% (5,088 / 34,366)", dr["delayed_n"] == 5088 and dr["closed_n"] == 34366 and round(dr["pct_among_closed"], 1) == 14.8)
check("Delay among all requests = 14.5% (5,088 / 35,164)", dr["all_n"] == 35164 and round(dr["pct_among_all"], 1) == 14.5)
rules_all = D.association_rules(strong=False)
delayed_rules = rules_all[rules_all["consequent"].str.contains("Delayed")]
base = (delayed_rules["confidence"] / delayed_rules["lift"])
# confidence and lift were saved rounded to 4 decimals, so the implied base rate may differ in the 4th decimal
check("Stage 5 association-rule base rate for delay equals 5,088 / 35,164 (saved values are rounded to 4 decimals)", np.allclose(base, 5088 / 35164, atol=3e-4), f"min {base.min():.4f} max {base.max():.4f} expected {5088/35164:.4f}")

# ------------------------------------------------------------------ 3. category shares and Stage 4 console facts
cd = D.distribution("Category_Name")
check("Category shares equal the Stage 4 output (30.1, 23.2, 16.4, 15.3, 7.7, 7.4)",
      cd["share_pct"].tolist() == [30.1, 23.2, 16.4, 15.3, 7.7, 7.4], str(cd["share_pct"].tolist()))
check("Short category names cover all 6 categories without collisions",
      set(D.analysis_table()["Category_Name"].unique()) == set(D.CATEGORY_SHORT) and len(set(D.CATEGORY_SHORT.values())) == 6)
hc = D.hourly_counts()
check("Peak hour = 14:00 with 3,033 requests", int(hc.loc[hc["requests"].idxmax(), "Report_Hour"]) == 14 and int(hc["requests"].max()) == 3033)
check("72.5% of requests created 07:00-16:59", round(100 * hc.loc[7:16, "requests"].sum() / hc["requests"].sum(), 1) == 72.5)
wa = D.weekday_average().set_index("Day_Name")["avg_requests_per_day"]
check("Weekday averages equal the Stage 4 output (Mon 1160.0 ... Sun 817.0)",
      wa.round(0).astype(int).to_dict() == {"Monday": 1160, "Tuesday": 1292, "Wednesday": 1151, "Thursday": 1389, "Friday": 1240, "Saturday": 797, "Sunday": 817}, str(wa.to_dict()))
dc = D.daily_counts()["requests"]
check("Daily requests: min 625, mean 1134, max 1536", dc.min() == 625 and round(dc.mean()) == 1134 and dc.max() == 1536)
ds = D.duration_summary()
check("Same-minute closures 1,072; under 1 hour 4,224; over 7 d 5,088; over 30 d 1,665; over 90 d 588",
      (ds["same_minute"], ds["under_1h"], ds["over_7d"], ds["over_30d"], ds["over_90d"]) == (1072, 4224, 5088, 1665, 588), str(ds))
check("Duration percentiles match Stage 4 (median 26.77 h, p90 239.26 h, p99 3145.77 h)",
      ds["percentiles"][50] == 26.77 and ds["percentiles"][90] == 239.26 and ds["percentiles"][99] == 3145.77, str(ds["percentiles"]))
bands = D.duration_bands()
check("Duration bands add up to all closed requests", int(bands["requests"].sum()) == 34366, str(bands["requests"].tolist()))
rc = D.recurrence_by("Category_Name").set_index("Category_Name")["recurring_pct"].to_dict()
check("Recurring rate by category equals Stage 4 (36.1, 27.3, 24.1, 17.1, 12.5, 8.5)",
      [rc["Water, Sewer & Drainage"], rc["Traffic Signals & Street Signs"], rc["Waste & Sanitation Condition"], rc["Street / Road Condition"], rc["Street Light Condition"], rc["Sidewalk / Curb Condition"]] == [36.1, 27.3, 24.1, 17.1, 12.5, 8.5], str(rc))
rb = D.recurrence_by("Borough_Name").set_index("Borough_Name")["recurring_pct"].to_dict()
check("Recurring rate by borough equals Stage 4 (28.7, 24.9, 23.9, 23.8, 18.9)",
      [rb["Manhattan"], rb["Brooklyn"], rb["Bronx"], rb["Queens"], rb["Staten Island"]] == [28.7, 24.9, 23.9, 23.8, 18.9], str(rb))
ro = D.recurrence_overall()
check("Overall recurrence 24.46% on 33,130 known locations", ro["n"] == 33130 and ro["pct"] == 24.46)
op = D.open_share_by("Category_Name").set_index("Category_Name")["pct_open"].to_dict()
check("Still-open share by category equals Stage 4 (Street Light 10.20, Water 3.37, Sidewalk 1.92 ...)",
      op["Street Light Condition"] == 10.2 and op["Water, Sewer & Drainage"] == 3.37 and op["Sidewalk / Curb Condition"] == 1.92 and op["Traffic Signals & Street Signs"] == 0.65, str(op))
dt = D.delay_by_time()
check("Delay by hour band equals Stage 4 (night 14.0, morning 13.8, afternoon 16.0, evening 14.4)", dt["hour_band"]["pct_delayed"].tolist() == [14.0, 13.8, 16.0, 14.4], str(dt["hour_band"]["pct_delayed"].tolist()))
check("Delay by weekday equals Stage 4 (Mon 17.3 ... Sun 13.5)", dt["weekday"]["pct_delayed"].tolist() == [17.3, 15.9, 14.5, 14.2, 14.0, 14.2, 13.5], str(dt["weekday"]["pct_delayed"].tolist()))
sm = D.same_minute_by_agency().set_index("Department_Code")["same_minute_pct"].to_dict()
check("Same-minute closures by agency (DEP 9.4, DOT 2.1, DPR 0.0, DSNY 0.0)", sm == {"DEP": 9.4, "DOT": 2.1, "DPR": 0.0, "DSNY": 0.0}, str(sm))
cov = D.location_coverage()
check("33,130 requests with coordinates, 5.8% missing", cov["with_coordinates"] == 33130 and cov["missing_pct"] == 5.8, str(cov))

# ------------------------------------------------------------------ 4. Stage 4 saved tables
for dim, fname in (("Category_Name", "resolution_by_category_name.csv"),
                   ("Department_Code", "resolution_by_department_code.csv"),
                   ("Borough_Name", "resolution_by_borough_name.csv")):
    saved_t = pd.read_csv(D.S4 / fname)
    mine = D.resolution_by(dim).set_index(dim).loc[saved_t[dim]].reset_index()
    ok, why = same_frames(mine[saved_t.columns], saved_t)
    check(f"Stage 4 table {fname} reproduced exactly", ok, why)
check("Stage 4 statistical tests file loads (17 tests)", len(D.statistical_tests()) == 17)

# ------------------------------------------------------------------ 5. day filter: SQL view vs feature table
for (a, b) in ((1, 15), (10, 31), (5, 5), (20, 28)):
    kf = D.kpis(a, b)
    sub = D.days_filter(D.analysis_table(), a, b)
    closed = sub[sub["Is_Closed"] == 1]
    ok = (kf["k1"] == len(sub) and kf["k3"] == len(closed)
          and abs(kf["k4"] - round(100 * len(closed) / len(sub), 2)) < 0.006
          and abs(kf["k5"] - round(closed["Duration_Hours"].mean() / 24, 2)) < 0.006
          and abs(kf["k8_pct"] - round(100 * sub["Is_Recurring"].mean(), 2)) < 0.006
          and abs(kf["k9_pct"] - round(100 * (closed["Duration_Hours"] <= 168).mean(), 2)) < 0.006)
    check(f"Day filter {a}-{b}: warehouse SQL equals feature-table recomputation", ok, str({x: kf[x] for x in ("k1", "k3", "k4", "k5", "k8_pct", "k9_pct")}))
check("Whole-month range returns the original validated values", D.kpis(1, 31)["k1"] == 35164 and D.kpis(1, 31)["k5"] == 7.86)

# ------------------------------------------------------------------ 6. daily curves (D7)
for kp in ("k1", "k4", "k5", "k8"):
    c = D.daily_curve(kp)
    check(f"Daily curve {kp}: 31 real daily points (each day has at least {D.MIN_DAILY_N} records)", c is not None and len(c) == 31)
check("No curve when fewer than 7 days are selected", D.daily_curve("k1", 3, 6) is None)
c1 = D.daily_curve("k1")
check("Daily requests curve equals the daily counts (sum 35,164)", int(c1["value"].sum()) == 35164)

# ------------------------------------------------------------------ 7. OLAP tools reproduce the saved OLAP results
A = D.analysis_table()


def olap_saved(name: str) -> pd.DataFrame:
    return pd.read_csv(next(D.OLAP_DIR.glob(f"{name}*.csv")))


def cmp_olap(label, mine, saved_df, key_cols=None, tol=0.011):
    cols = list(saved_df.columns)
    mine = mine[cols].reset_index(drop=True)
    if key_cols:
        mine = mine.sort_values(key_cols).reset_index(drop=True)
        saved_df = saved_df.sort_values(key_cols).reset_index(drop=True)
    ok, why = same_frames(mine, saved_df, tol)
    check(f"OLAP {label} reproduced", ok, why)


apex = D.olap_aggregate(A, [])
s = olap_saved("OLAP_00")
check("OLAP apex: requests, closed, resolution %, average days",
      int(apex.requests[0]) == int(s.requests[0]) and int(apex.closed[0]) == int(s.closed[0]) and abs(apex.resolution_pct[0] - s.resolution_pct[0]) < 0.006 and abs(apex.avg_days[0] - s.avg_days[0]) < 0.006)
cmp_olap("01a slice Brooklyn by category", D.olap_aggregate(D.olap_filter(A, {"Borough_Name": ["Brooklyn"]}), ["Category_Name"]), olap_saved("OLAP_01a"), ["Category_Name"])
cmp_olap("01b slice Street Light by borough", D.olap_aggregate(D.olap_filter(A, {"Category_Code": ["LGHT"]}), ["Borough_Name"]), olap_saved("OLAP_01b"), ["Borough_Name"])
cmp_olap("01c slice weekend by category", D.olap_aggregate(D.olap_filter(A, {"Is_Weekend": [1]}), ["Category_Name"]), olap_saved("OLAP_01c"), ["Category_Name"])
dice_a = D.olap_filter(D.days_filter(A, 1, 15), {"Category_Code": ["ROAD", "SIDE"], "Borough_Name": ["Brooklyn", "Queens"]})
cmp_olap("02a dice road+sidewalk, Brooklyn+Queens, 1-15 Jan", D.olap_aggregate(dice_a, ["Category_Name", "Borough_Name"]), olap_saved("OLAP_02a"), ["Category_Name", "Borough_Name"])
dice_b = D.olap_filter(A, {"Department_Code": ["DOT", "DSNY"], "Borough_Name": ["Manhattan", "Bronx"], "Is_Weekend": [0]})
cmp_olap("02b dice DOT+DSNY, Manhattan+Bronx, weekdays", D.olap_aggregate(dice_b, ["Department_Code", "Borough_Name"]), olap_saved("OLAP_02b"), ["Department_Code", "Borough_Name"])

r03a = D.olap_rollup(A, "Location", "Borough_Name")
s03a = olap_saved("OLAP_03a")
mine03a = r03a.rename(columns={})[["Borough_Name", "requests", "avg_days"]]
mine03a.insert(1, "Incident_Zip", "ALL")
mine03a["Borough_Name"] = mine03a["Borough_Name"].replace({"ALL": "ALL"})
cmp_olap("03a roll-up borough and city total", mine03a, s03a, ["Borough_Name"])
grp = D.olap_aggregate(A, ["Category_Group"]).rename(columns={"Category_Group": "member"}); grp.insert(0, "level_name", "Category Group")
cat = D.olap_aggregate(A, ["Category_Name"]).rename(columns={"Category_Name": "member"}); cat.insert(0, "level_name", "Category")
allr = D.olap_aggregate(A, []); allr.insert(0, "member", "ALL"); allr.insert(0, "level_name", "All")
cmp_olap("03b roll-up category type to group", pd.concat([grp, cat, allr], ignore_index=True), olap_saved("OLAP_03b"), ["level_name", "member"])
wk = A.groupby("Week_Of_Year").agg(first_day_in_data=("Report_Date", "min"), last_day_in_data=("Report_Date", "max"), days_with_requests=("Day_Of_Month", "nunique"), requests=("Report_ID", "count")).reset_index()
wk["requests_per_day"] = (wk["requests"] / wk["days_with_requests"]).round(1)
wk["avg_days"] = D.olap_aggregate(A, ["Week_Of_Year"]).set_index("Week_Of_Year").loc[wk["Week_Of_Year"], "avg_days"].to_numpy()
wk["first_day_in_data"] = wk["first_day_in_data"].dt.strftime("%Y-%m-%d"); wk["last_day_in_data"] = wk["last_day_in_data"].dt.strftime("%Y-%m-%d")
cmp_olap("03c roll-up day to week", wk, olap_saved("OLAP_03c"), ["Week_Of_Year"])

lvl, t04a = D.olap_drill(A, "Category", [])
cmp_olap("04a drill level 1 (category group)", t04a[["Category_Group", "requests", "avg_days"]], olap_saved("OLAP_04a"), ["Category_Group"])
lvl, t04b = D.olap_drill(A, "Category", ["Lighting & Signals"])
t04b.insert(0, "Category_Group", "Lighting & Signals")
cmp_olap("04b drill level 2 (category in Lighting & Signals)", t04b[["Category_Group", "Category_Name", "requests", "avg_days"]], olap_saved("OLAP_04b"), ["Category_Name"])
lvl, t04c = D.olap_drill(A, "Category", ["Lighting & Signals", "Street Light Condition"])
t04c.insert(0, "Category_Name", "Street Light Condition")
cmp_olap("04c drill level 3 (complaint type in Street Light)", t04c[["Category_Name", "Complaint_Type", "requests", "avg_days"]], olap_saved("OLAP_04c"), ["Complaint_Type"])
lvl, t04d = D.olap_drill(A, "Category", ["Lighting & Signals", "Street Light Condition", "Street Light Condition"])
t04d = t04d.sort_values("requests", ascending=False).head(10); t04d.insert(0, "Complaint_Type", "Street Light Condition")
s04d = olap_saved("OLAP_04d")
check("OLAP 04d drill level 4 (top-10 descriptors) reproduced",
      sorted(zip(t04d["Descriptor"], t04d["requests"])) == sorted(zip(s04d["Descriptor"], s04d["requests"])) and
      np.allclose(t04d.set_index("Descriptor").loc[s04d["Descriptor"], "avg_days"].to_numpy(float), s04d["avg_days"].to_numpy(float), atol=0.011))
lvl, t04e = D.olap_drill(A, "Location", ["Brooklyn"])
t04e = t04e.sort_values("requests", ascending=False).head(10); t04e.insert(0, "Borough_Name", "Brooklyn")
s04e = olap_saved("OLAP_04e")
t04e["Incident_Zip"] = t04e["Incident_Zip"].astype(str); s04e["Incident_Zip"] = s04e["Incident_Zip"].astype(str)
cmp_olap("04e drill borough to ZIP (Brooklyn top 10)", t04e[["Borough_Name", "Incident_Zip", "requests", "avg_days"]], s04e, ["Incident_Zip"])
top_zip = str(s04e["Incident_Zip"].iloc[0])
lvl, t04f = D.olap_drill(A, "Location", ["Brooklyn", int(top_zip) if A["Incident_Zip"].dtype.kind in "iu" else top_zip])
t04f = t04f.sort_values("requests", ascending=False).head(10)
s04f = olap_saved("OLAP_04f")
check("OLAP 04f drill ZIP to grid cell (top ZIP) reproduced (request counts of the top-10 cells)",
      sorted(t04f["requests"].tolist()) == sorted(s04f["requests"].tolist()), f"{sorted(t04f['requests'].tolist())} vs {sorted(s04f['requests'].tolist())}")

p05a = D.olap_pivot(A, "Category_Name", "Borough_Name", "requests")
p05a.columns = [str(c).replace(" ", "_") for c in p05a.columns]
s05a = olap_saved("OLAP_05a")
p05a = p05a.drop(index="Total").reset_index()
cmp_olap("05a pivot category x borough (requests)", p05a[s05a.columns.tolist()], s05a, ["Category_Name"])
p05b = D.olap_pivot(A, "Category_Name", "Borough_Name", "avg_days")
p05b.columns = [str(c).replace(" ", "_") for c in p05b.columns]
s05b = olap_saved("OLAP_05b")
p05b = p05b.drop(index="Total").rename(columns={"Total": "All_Boroughs"}).reset_index()
cmp_olap("05b pivot category x borough (average days)", p05b[s05b.columns.tolist()], s05b, ["Category_Name"])
A2 = A.assign(Wd=A["Day_Name"].str[:3])
p05c = D.olap_pivot(A2, "Department_Code", "Wd", "requests")
p05c = p05c.drop(index="Total").reset_index()
s05c = olap_saved("OLAP_05c")
cmp_olap("05c pivot agency x weekday (requests)", p05c[s05c.columns.tolist()], s05c, ["Department_Code"])

# ------------------------------------------------------------------ 8. saved Stage 5 results
h = D.hotspots()
check("68 saved DBSCAN hotspots, 33,130 located requests behind the map", len(h) == 68 and len(D.map_points()) == 33130)
check("Hotspot filters use only the saved category and borough",
      len(D.hotspots(boroughs=["Brooklyn"])) == (h["borough"] == "Brooklyn").sum() and
      len(D.hotspots(categories=["Street Light Condition"])) == (h["main_category"] == "Street Light Condition").sum())
check("Map filters: category, borough, ZIP and days narrow the density layer",
      len(D.map_points(1, 10)) < 33130 and len(D.map_points(categories=["Street Light Condition"])) > 0
      and len(D.map_points(boroughs=["Bronx"])) < 33130 and len(D.map_points(zips=[11220])) > 0)
mc = D.model_comparison()
check("Model comparison: 5 models, Gradient boosting test ROC-AUC 0.8947", len(mc) == 5 and abs(float(mc.loc[mc["Model"] == "Gradient boosting", "Test ROC-AUC"].iloc[0]) - 0.8947) < 1e-9)
fi = D.feature_importance()
check("Feature importance: 13 features, Descriptor_Top first (0.1069)", len(fi) == 13 and fi.iloc[0]["feature"] == "Descriptor_Top" and abs(fi.iloc[0]["auc_drop"] - 0.1069) < 1e-9)
check("Risk segments (30) and strong rules (22) load", len(D.risk_segments()) == 30 and len(D.association_rules()) == 22)

# ------------------------------------------------------------------ 9. nothing was written to the project
check("Warehouse file unchanged by the data layer (SHA-256 before = after)", sha(D.DB_PATH) == db_hash_before)

# ------------------------------------------------------------------ report
import platform                       # noqa: E402
from importlib import metadata       # noqa: E402


def pinned_versions() -> dict[str, str]:
    pins = {}
    for line in (D.ROOT / "dashboard" / "requirements.txt").read_text(encoding="utf-8").splitlines():
        line = line.split("#")[0].strip()
        if "==" in line:
            name, ver = line.split("==")
            pins[name.strip().lower()] = ver.strip()
    return pins


def installed(name: str) -> str:
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return "not installed"


pins = pinned_versions()
env_rows = [("Python", platform.python_version(), "3.15.2 (reported by the user; not pinned in requirements)")]
env_rows += [(n, installed(n), pins.get(n, "-")) for n in ("pandas", "numpy", "streamlit", "plotly")]
matches = all(inst == pins.get(n) for n, inst, _ in env_rows[1:3])
passed = sum(1 for _, ok, _ in RESULTS if ok)
lines = ["# FIXORA data layer - verification results",
         "",
         f"Run: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
         f"Result: **{passed} of {len(RESULTS)} checks passed**",
         "",
         "## Environment of this run",
         "",
         "| Component | Used in this run | Pinned for the dashboard (requirements.txt) |",
         "|---|---|---|"]
lines += [f"| {n} | {inst} | {pin} |" for n, inst, pin in env_rows]
lines += ["",
          ("The versions used in this run **match** the pinned pandas and NumPy versions." if matches else
           "The versions used in this run **differ** from the pinned pandas and NumPy versions. The checks below prove the data layer on the "
           "versions listed above only; they do not prove it on the pinned versions. Run this script again after installing the pinned "
           "requirements (`python dashboard\\tests\\verify_data_layer.py`); this file is then rewritten with the pinned versions."),
          "(Streamlit and Plotly are not used by this script.)",
          "",
          "## Checks",
          "",
          "| # | Check | Result |", "|---|---|---|"]
for i, (n, ok, d) in enumerate(RESULTS, 1):
    lines.append(f"| {i} | {n} | {'PASS' if ok else 'FAIL ' + d} |")
(HERE / "verification_results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"\n{passed} of {len(RESULTS)} checks passed")
sys.exit(0 if passed == len(RESULTS) else 1)
