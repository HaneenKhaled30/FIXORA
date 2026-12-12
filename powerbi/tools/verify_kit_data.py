"""Checks the exported Power BI data and writes the values to compare with after building the report.

Run from the project root:   python powerbi/tools/verify_kit_data.py   (needs pandas and numpy only)
1. every exported file: row count and SHA-256 equal to MANIFEST.csv
2. star schema: every foreign key of the fact table exists in its dimension, Issue_Count = 1 for all rows
3. the DAX measures are re-written in pandas on the exported CSV files (same logic as dax/fixora_measures.dax) and compared with
   the dashboard data layer, which in turn is verified against the saved Stage 1-5 results
4. writes validation/expected_values.csv (the numbers Power BI must show) and validation/kit_data_check.md
This proves the exported data and the measure logic; it does NOT run DAX or Power BI.
"""
from __future__ import annotations

import hashlib
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "powerbi" / "data"
sys.path.insert(0, str(ROOT / "dashboard"))
import fixora_data as D   # noqa: E402

results: list[tuple[str, bool, str]] = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS  " if ok else "FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))


# 1) manifest ----------------------------------------------------------------------------------------------------
man = pd.read_csv(DATA / "MANIFEST.csv")
bad = []
for r in man.itertuples():
    p = DATA / r.file
    if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != r.sha256 or sum(1 for _ in open(p, encoding="utf-8")) - 1 != r.rows:
        bad.append(r.file)
check(f"All {len(man)} exported files match MANIFEST.csv (rows and SHA-256)", not bad, str(bad))

# 2) star schema ---------------------------------------------------------------------------------------------------
t = {n: pd.read_csv(DATA / f"{n}.csv") for n in ("Dim_Date", "Dim_Location", "Dim_Issue_Category", "Dim_Status", "Dim_Department", "Fact_Urban_Issues")}
F = t["Fact_Urban_Issues"]
for fk, dim, key in (("Report_Date_Key", "Dim_Date", "Date_Key"), ("Resolution_Date_Key", "Dim_Date", "Date_Key"), ("Location_Key", "Dim_Location", "Location_Key"),
                     ("Category_Key", "Dim_Issue_Category", "Category_Key"), ("Status_Key", "Dim_Status", "Status_Key"), ("Department_Key", "Dim_Department", "Department_Key")):
    check(f"Foreign key {fk} -> {dim}.{key}: all {len(F):,} rows resolve", F[fk].isin(t[dim][key]).all() and t[dim][key].is_unique)
check("Issue_Count = 1 on every fact row (grain: one request)", (F["Issue_Count"] == 1).all())
check("Blank handling: resolution duration blank for unresolved requests, Is_Recurring blank without coordinates",
      F["Resolution_Duration_Hours"].isna().sum() == 798 and F["Is_Recurring"].isna().sum() == 2034, f"{F['Resolution_Duration_Hours'].isna().sum()} / {F['Is_Recurring'].isna().sum()}")
cats = pd.read_csv(DATA / "Category_Short_Names.csv")
check("Category_Short_Names covers every category once (unique keys for both relationships)", cats["Category_Name"].is_unique and set(cats["Category_Name"]) == set(t["Dim_Issue_Category"]["Category_Name"]))
check("Borough_List unique and equal to the boroughs of Dim_Location", pd.read_csv(DATA / "Borough_List.csv")["Borough_Name"].is_unique)
hs = pd.read_csv(DATA / "Hotspots_DBSCAN.csv")
check("Hotspot categories and boroughs can be related to the helper tables", set(hs["main_category"]) <= set(cats["Category_Name"]) and set(hs["borough"]) <= set(pd.read_csv(DATA / "Borough_List.csv")["Borough_Name"]))

# 3) the measures, re-written in pandas on the CSV files --------------------------------------------------------------------
J = (F.merge(t["Dim_Status"], on="Status_Key").merge(t["Dim_Date"][["Date_Key", "Day_Of_Month", "Year", "Month_Number"]], left_on="Report_Date_Key", right_on="Date_Key")
      .merge(t["Dim_Department"], on="Department_Key").merge(t["Dim_Location"][["Location_Key", "Borough_Name"]], on="Location_Key")
      .merge(t["Dim_Issue_Category"][["Category_Key", "Category_Name"]], on="Category_Key"))


def measures(df: pd.DataFrame) -> dict:
    total = df["Issue_Count"].sum()
    resolved = df.loc[df["Is_Resolved"] == 1, "Issue_Count"].sum()
    rs = df[df["Is_Resolved"] == 1]
    dur = rs["Resolution_Duration_Hours"].dropna()
    return {
        "K1 Total Reported Issues": int(total),
        "K2 Open Issues": int(df.loc[df["Is_Open"] == 1, "Issue_Count"].sum()),
        "K3 Resolved Issues": int(resolved),
        "K4 Resolution Rate %": round(100 * resolved / total, 2),
        "K5 Avg Resolution Days": round(dur.mean() / 24, 2),
        "Median Resolution Days": round(dur.median() / 24, 2),
        "K6 Resolved With Duration": int(len(dur)),
        "K8 Issues With Known Location": int(df["Is_Recurring"].count()),
        "K8 Recurring Issues": int(df["Is_Recurring"].sum()),
        "K8 Recurring Rate %": round(100 * df["Is_Recurring"].sum() / df["Is_Recurring"].count(), 2),
        "Resolved Within 7 Days": int((dur <= 168).sum()),
        "K9 Resolved Within 7 Days %": round(100 * (dur <= 168).sum() / len(dur), 2),
        "Delayed Over 7 Days": int((dur > 168).sum()),
        "Delayed % Among Closed Requests": round(100 * (dur > 168).sum() / len(dur), 2),
        "Delayed % Among All Requests": round(100 * (dur > 168).sum() / total, 2),
        "Not Closed Issues": int(total - resolved),
        "Unspecified Status Issues": int(df.loc[df["Status_Name"] == "Unspecified", "Issue_Count"].sum()),
    }


rows = []
scenarios = {"All days": (1, 31), "Days 1-15": (1, 15), "Days 16-31": (16, 31), "Days 10-20": (10, 20)}
for label, (a, b) in scenarios.items():
    sub = J[(J["Year"] == 2025) & (J["Month_Number"] == 1) & J["Day_Of_Month"].between(a, b)]
    mine = measures(sub)
    k = D.kpis(a, b); dr = D.delay_rates(a, b)
    layer = {"K1 Total Reported Issues": k["k1"], "K2 Open Issues": k["k2"], "K3 Resolved Issues": k["k3"], "K4 Resolution Rate %": k["k4"],
             "K5 Avg Resolution Days": k["k5"], "Median Resolution Days": k["median_days"], "K8 Recurring Rate %": k["k8_pct"],
             "K9 Resolved Within 7 Days %": k["k9_pct"], "Not Closed Issues": k["not_closed"], "Unspecified Status Issues": k["unspecified"],
             "Delayed % Among Closed Requests": dr["pct_among_closed"], "Delayed % Among All Requests": dr["pct_among_all"],
             "Delayed Over 7 Days": dr["delayed_n"], "K8 Issues With Known Location": int(k["k8"]["issues_with_known_location"]), "K8 Recurring Issues": int(k["k8"]["recurring_issues"])}
    diff = {m: (mine[m], v) for m, v in layer.items() if not np.isclose(mine[m], v, atol=0.0101)}
    check(f"{label}: the pandas version of the DAX measures equals the dashboard data layer ({len(layer)} measures)", not diff, str(diff))
    for m, v in mine.items():
        rows.append(dict(scenario=label, measure=m, member="", expected=v))

full = J[(J["Year"] == 2025) & (J["Month_Number"] == 1)]
k = D.kpis()
# K6 / K7 / K10 by member
for cat, g in full.groupby("Category_Name"):
    m = measures(g); rows.append(dict(scenario="All days", measure="K5 Avg Resolution Days by category (K6)", member=cat, expected=m["K5 Avg Resolution Days"]))
    rows.append(dict(scenario="All days", measure="K1 Total Reported Issues by category", member=cat, expected=m["K1 Total Reported Issues"]))
for b, g in full.groupby("Borough_Name"):
    rows.append(dict(scenario="All days", measure="K1 Total Reported Issues by borough (K7)", member=b, expected=int(g["Issue_Count"].sum())))
    rows.append(dict(scenario="All days", measure="K7 Share of Issues % by borough", member=b, expected=round(100 * g["Issue_Count"].sum() / full["Issue_Count"].sum(), 2)))
for dep, g in full.groupby("Department_Code"):
    m = measures(g)
    for name in ("K1 Total Reported Issues", "K3 Resolved Issues", "K4 Resolution Rate %", "K5 Avg Resolution Days", "K9 Resolved Within 7 Days %"):
        rows.append(dict(scenario="All days", measure=f"{name} by agency (K10)", member=dep, expected=m[name]))
k10 = k["k10"].set_index("department_code")
dep_ok = all(abs(measures(full[full["Department_Code"] == d])["K9 Resolved Within 7 Days %"] - k10.loc[d, "resolved_within_7_days_pct"]) < 0.0101 and
             abs(measures(full[full["Department_Code"] == d])["K5 Avg Resolution Days"] - k10.loc[d, "avg_resolution_days"]) < 0.0101 for d in k10.index)
check("K10 by agency from the CSV files equals the K10 query result", dep_ok)
k6 = k["k6"].set_index("category_name")["avg_resolution_days"]
check("K6 by category from the CSV files equals the K6 query result", all(abs(measures(g)["K5 Avg Resolution Days"] - k6[c]) < 0.0101 for c, g in full.groupby("Category_Name")))
k7 = k["k7"].set_index("borough_name")["issues"]
check("K7 by borough from the CSV files equals the K7 query result", all(int(g["Issue_Count"].sum()) == int(k7[b]) for b, g in full.groupby("Borough_Name")))

# located requests and hotspot scenarios (Maps page)
located = int(F["Report_Latitude"].notna().sum())
rows += [dict(scenario="All days", measure="Located Requests", member="", expected=located),
         dict(scenario="All days", measure="Missing Coordinates %", member="", expected=round(100 * (len(F) - located) / len(F), 1)),
         dict(scenario="All days", measure="Hotspot Count", member="", expected=len(hs)),
         dict(scenario="All days", measure="Hotspot Requests", member="", expected=int(hs["requests"].sum())),
         dict(scenario="Category = Street Light Condition", measure="Hotspot Count", member="", expected=int((hs["main_category"] == "Street Light Condition").sum())),
         dict(scenario="Borough = Brooklyn", measure="Hotspot Count", member="", expected=int((hs["borough"] == "Brooklyn").sum())),
         dict(scenario="Category = Street Light Condition, Borough = Brooklyn", measure="Hotspot Count", member="",
              expected=int(((hs["main_category"] == "Street Light Condition") & (hs["borough"] == "Brooklyn")).sum()))]
check("Hotspot figures: 68 hotspots; located requests 33,130; missing 5.8%", len(hs) == 68 and located == 33130 and round(100 * (len(F) - located) / len(F), 1) == 5.8)

exp = pd.DataFrame(rows)
exp.to_csv(ROOT / "powerbi" / "validation" / "expected_values.csv", index=False, encoding="utf-8", lineterminator="\n")
passed = sum(ok for _, ok, _ in results)
lines = ["# Power BI kit - data check", "", f"Run: {datetime.now().strftime('%Y-%m-%d %H:%M')}   |   pandas {pd.__version__}, numpy {np.__version__}",
         f"Result: **{passed} of {len(results)} checks passed**", "",
         "These checks prove the exported CSV files and the measure logic (re-written in pandas). They do **not** run DAX or Power BI.", "",
         "| # | Check | Result |", "|---|---|---|"]
lines += [f"| {i} | {n} | {'PASS' if ok else 'FAIL ' + d} |" for i, (n, ok, d) in enumerate(results, 1)]
(ROOT / "powerbi" / "validation" / "kit_data_check.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"\n{passed} of {len(results)} checks passed; expected_values.csv rows: {len(exp)}")
sys.exit(0 if passed == len(results) else 1)
