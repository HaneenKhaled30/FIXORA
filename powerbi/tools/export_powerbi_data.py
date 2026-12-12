"""Exports the FIXORA data that the Power BI report loads (CSV, UTF-8).

Run from the project root:   python powerbi/tools/export_powerbi_data.py
Reads only: database/fixora_dw.sqlite (opened read-only) and the saved Stage 4/5 result files.
Nothing is re-trained or re-computed: warehouse tables are exported row for row, saved result files are copied as they
are (one header fix is documented below). Two small helper tables are derived from the warehouse itself.
Writes powerbi/data/*.csv and powerbi/data/MANIFEST.csv (rows, columns, SHA-256, origin of every file).
"""
from __future__ import annotations

import hashlib
import shutil
import sqlite3
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "powerbi" / "data"
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "dashboard"))
from fixora_data import CATEGORY_SHORT   # noqa: E402  (the approved short category names, decision D25)

manifest: list[dict] = []


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def record(name: str, origin: str, kind: str) -> None:
    df = pd.read_csv(OUT / name, nrows=0)
    rows = sum(1 for _ in open(OUT / name, encoding="utf-8")) - 1
    manifest.append({"file": name, "rows": rows, "columns": len(df.columns), "sha256": sha(OUT / name), "kind": kind, "origin": origin})


# 1) Star schema, exported row for row from the warehouse ---------------------------------------------------------
con = sqlite3.connect((ROOT / "database" / "fixora_dw.sqlite").resolve().as_uri() + "?mode=ro", uri=True)
for table in ("Dim_Date", "Dim_Location", "Dim_Issue_Category", "Dim_Status", "Dim_Department", "Fact_Urban_Issues"):
    df = pd.read_sql_query(f"SELECT * FROM {table} ORDER BY 1", con)
    df.to_csv(OUT / f"{table}.csv", index=False, encoding="utf-8", lineterminator="\n")
    record(f"{table}.csv", f"database/fixora_dw.sqlite, table {table}", "warehouse table")

# 2) Helper tables derived from the warehouse (they only list values that already exist) -------------------------------
cats = pd.read_sql_query("SELECT DISTINCT Category_Name FROM Dim_Issue_Category ORDER BY 1", con)
cats["Short_Name"] = cats["Category_Name"].map(CATEGORY_SHORT)
assert cats["Short_Name"].notna().all() and cats["Short_Name"].is_unique
cats.to_csv(OUT / "Category_Short_Names.csv", index=False, encoding="utf-8", lineterminator="\n")
record("Category_Short_Names.csv", "distinct Category_Name of Dim_Issue_Category + approved short names (D25)", "helper table")
boro = pd.read_sql_query("SELECT DISTINCT Borough_Name FROM Dim_Location ORDER BY 1", con)
boro.to_csv(OUT / "Borough_List.csv", index=False, encoding="utf-8", lineterminator="\n")
record("Borough_List.csv", "distinct Borough_Name of Dim_Location", "helper table")
con.close()

# 3) Saved Stage 4 / Stage 5 results (copied byte for byte) -------------------------------------------------------------
copies = {
    "Hotspots_DBSCAN.csv": "reports/stage5/spatial_hotspots_dbscan.csv",
    "Model_Comparison.csv": "reports/stage5/classification_model_comparison.csv",
    "Model_Robustness.csv": "reports/stage5/classification_robustness.csv",
    "Risk_Segments.csv": "reports/stage5/delay_risk_segments.csv",
    "Rules_Strong.csv": "reports/stage5/association_rules_strong.csv",
    "Rules_All_Target.csv": "reports/stage5/association_rules_all_target_rules.csv",
    "Stage4_Resolution_By_Category.csv": "reports/stage4/resolution_by_category_name.csv",
    "Stage4_Resolution_By_Agency.csv": "reports/stage4/resolution_by_department_code.csv",
    "Stage4_Resolution_By_Borough.csv": "reports/stage4/resolution_by_borough_name.csv",
    "Stage4_Statistical_Tests.csv": "reports/stage4/statistical_tests.csv",
}
for dest, src in copies.items():
    shutil.copyfile(ROOT / src, OUT / dest)
    assert sha(OUT / dest) == sha(ROOT / src)
    record(dest, src, "saved result (byte-identical copy)")

# the permutation-importance file has an empty first header; only the header cell is filled ("feature")
src = ROOT / "reports" / "stage5" / "classification_permutation_importance.csv"
lines = src.read_text(encoding="utf-8").splitlines()
assert lines[0].startswith(",")
(OUT / "Feature_Importance.csv").write_text("\n".join(["feature" + lines[0]] + lines[1:]) + "\n", encoding="utf-8")
record("Feature_Importance.csv", "reports/stage5/classification_permutation_importance.csv (empty first header named 'feature')", "saved result (header named)")

# Stage 7 insights table is added by docs/build_stage7.py when it exists
extra = ROOT / "powerbi" / "data" / "Stage7_Insights.csv"
if extra.exists():
    record("Stage7_Insights.csv", "docs/stage7_insights.json (Stage 7)", "Stage 7 table")
    record("Stage7_Evidence.csv", "docs/stage7_insights.json (Stage 7)", "Stage 7 table")
    record("Stage7_Recommendations.csv", "docs/stage7_insights.json (Stage 7)", "Stage 7 table")

pd.DataFrame(manifest).to_csv(OUT / "MANIFEST.csv", index=False, encoding="utf-8", lineterminator="\n")
print(pd.DataFrame(manifest)[["file", "rows", "columns", "kind"]].to_string(index=False))
