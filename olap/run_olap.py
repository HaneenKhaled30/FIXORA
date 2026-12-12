"""FIXORA Stage 3: run the OLAP queries against the SQLite warehouse and cross-check with pandas.

Usage (from the project root):  python olap/run_olap.py
Writes: reports/olap/<query_name>.csv for every query and reports/olap_results.md (all tables).
Exit code 0 only if every pandas cross-check passes.
"""
import re
import sqlite3
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "database" / "fixora_dw.sqlite"
SQL = ROOT / "olap" / "olap_queries.sql"
CLEAN = ROOT / "data" / "cleaned" / "fixora_issues_cleaned.csv"
OUT = ROOT / "reports" / "olap"
OUT.mkdir(parents=True, exist_ok=True)


def parse_queries(text):
    """Split the SQL file on '-- NAME:' markers; keep only the SQL statement of each block."""
    blocks = re.split(r"^-- NAME:\s*", text, flags=re.M)[1:]
    queries = []
    for b in blocks:
        name, _, rest = b.partition("\n")
        stmt = []
        for line in rest.splitlines():
            if line.startswith("-- ===="):      # next section banner ends the block
                break
            stmt.append(line)
        queries.append((name.strip(), "\n".join(stmt).strip()))
    return queries


def md_table(df):
    df = df.copy()
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for _, r in df.iterrows():
        cells = []
        for v in r:
            if pd.isna(v):
                cells.append("")
            elif isinstance(v, float):
                cells.append(f"{v:,.2f}")
            elif isinstance(v, (int,)) or hasattr(v, "item") and float(v).is_integer() and not isinstance(v, str):
                cells.append(f"{int(v):,}")
            else:
                cells.append(str(v))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main():
    con = sqlite3.connect(DB)
    results = {}
    for name, stmt in parse_queries(SQL.read_text(encoding="utf-8")):
        df = pd.read_sql_query(stmt, con)
        df.to_csv(OUT / f"{name}.csv", index=False)
        results[name] = df
    con.close()

    # ---------- independent cross-check with pandas on the cleaned CSV ----------
    c = pd.read_csv(CLEAN)
    c["date"] = pd.to_datetime(c["Reported_Time"]).dt.date.astype(str)
    c["closed"] = (c["Status_Name"] == "Closed").astype(int)
    checks = []

    def check(label, sql_value, pd_value):
        ok = abs(float(sql_value) - float(pd_value)) < 0.011
        checks.append((label, sql_value, pd_value, "PASS" if ok else "FAIL"))

    r = results["OLAP_00_apex_all_measures"].iloc[0]
    check("apex requests", r.requests, len(c))
    check("apex avg_days (K5)", r.avg_days, c.Resolution_Duration_Hours.mean() / 24)
    check("apex within7d_pct (K9)", r.within7d_pct, 100 * (c.Resolution_Duration_Hours.dropna() <= 168).mean())

    s = results["OLAP_01a_slice_borough_brooklyn_by_category"]
    check("slice Brooklyn total", s.requests.sum(), (c.Borough_Name == "Brooklyn").sum())

    d = results["OLAP_02a_dice_road_sidewalk_brooklyn_queens_1_to_15_jan"]
    m = (c.Category_Code.isin(["ROAD", "SIDE"]) & c.Borough_Name.isin(["Brooklyn", "Queens"])
         & (c.date >= "2025-01-01") & (c.date <= "2025-01-15"))
    check("dice sub-cube total", d.requests.sum(), m.sum())

    p = results["OLAP_05a_pivot_category_x_borough_requests"].set_index("Category_Name")
    pv = c.pivot_table(index="Category_Name", columns="Borough_Name", values="Issue_Count", aggfunc="sum", fill_value=0)
    check("pivot grand total", p["Total"].sum(), pv.values.sum())
    check("pivot Waste x Brooklyn", p.loc["Waste & Sanitation Condition", "Brooklyn"],
          pv.loc["Waste & Sanitation Condition", "Brooklyn"])

    pb = results["OLAP_05b_pivot_category_x_borough_avg_days"].set_index("Category_Name")
    pvb = c.pivot_table(index="Category_Name", columns="Borough_Name", values="Resolution_Duration_Hours", aggfunc="mean") / 24
    check("pivot avg_days Sidewalk x Queens", pb.loc["Sidewalk / Curb Condition", "Queens"],
          pvb.loc["Sidewalk / Curb Condition", "Queens"])

    ru = results["OLAP_03a_rollup_location_borough_zip_city"]
    check("roll-up city total", ru[ru.Borough_Name == "ALL"].requests.iloc[0], len(c))
    check("roll-up borough subtotals sum", ru[ru.Borough_Name != "ALL"].requests.sum(), len(c))

    rg = results["OLAP_03b_rollup_category_type_to_group"]
    check("roll-up group level sum", rg[rg.level_name == "Category Group"].requests.sum(), len(c))
    check("roll-up category level sum", rg[rg.level_name == "Category"].requests.sum(), len(c))

    wk = results["OLAP_03c_rollup_time_day_to_week"]
    check("roll-up weeks sum", wk.requests.sum(), len(c))

    dr = results["OLAP_04c_drill_level3_complaint_type_within_street_light"]
    check("drill level 3 total", dr.requests.sum(), (c.Category_Name == "Street Light Condition").sum())
    dd = results["OLAP_04d_drill_level4_descriptor_within_street_light"]
    check("drill level 4 top descriptor count", dd.requests.iloc[0],
          c[c.Category_Name == "Street Light Condition"].Descriptor.value_counts().iloc[0])
    g = results["OLAP_04a_drill_level1_category_group"]
    check("drill level 1 slowest group is Lighting & Signals", int(g.Category_Group.iloc[0] == "Lighting & Signals"), 1)

    # ---------- results markdown ----------
    lines = ["# FIXORA Stage 3: OLAP Results", "",
             "*Generated by `olap/run_olap.py` from `olap/olap_queries.sql` against `database/fixora_dw.sqlite` "
             "(real NYC 311 data, January 2025, FIXORA scope). Avg days = average over Closed requests.*", "",
             "## Cross-check (SQL result vs pandas on the cleaned CSV)", "",
             "| Check | SQL | pandas | Result |", "|---|---|---|---|"]
    for lab, a, b, ok in checks:
        lines.append(f"| {lab} | {float(a):,.2f} | {float(b):,.2f} | {ok} |")
    for name, df in results.items():
        lines += ["", f"## {name}", "", md_table(df)]
    (ROOT / "reports" / "olap_results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    failed = [x for x in checks if x[3] != "PASS"]
    print(f"{len(results)} queries executed, {len(checks)} cross-checks, {len(failed)} failed")
    for lab, a, b, ok in checks:
        print(f"  {ok}  {lab}: SQL={a} pandas={b}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
