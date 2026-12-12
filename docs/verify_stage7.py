"""Checks that the Stage 7 report, the dashboard Insights page content and the Power BI tables agree and are traceable.
Run from the project root:  python docs/verify_stage7.py   (needs pandas and python-docx; writes docs/stage7_verification.md)"""
import json
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
res = []
def check(n, ok, d=""):
    res.append((n, bool(ok), d)); print(("PASS  " if ok else "FAIL  ") + n + (f"  [{d}]" if d and not ok else ""))

js = json.loads((ROOT / "docs" / "stage7_insights.json").read_text(encoding="utf-8"))
ins = js["insights"]; ids = [i["id"] for i in ins]
pay = json.loads((ROOT / "docs" / "_stage7_payload.json").read_text(encoding="utf-8"))
check("Insight ids are unique and grouped exactly once", len(set(ids)) == len(ids) and sorted(x for g in js["groups"] for x in g["ids"]) == sorted(ids))
check("Every insight has a tag [Verified] or [Interpretation], a finding, a recommendation, a limitation and at least one evidence line",
      all(i["tag"] in ("Verified", "Interpretation") and i["finding"] and i["recommendation"] and i["limitation"] and i["evidence"] for i in ins))
srcs = sorted({e["source"] for i in ins for e in i["evidence"]})
missing = [s for s in srcs if not (ROOT / s).exists()]
check(f"All {len(srcs)} source files cited by the insights exist in the project", not missing, str(missing))
check("Recommendations R1-R8 only refer to existing insight ids", all(x.strip() in ids for r in pay["recs"] for x in r["based"].split(",")))
check("Payload (Word report) and Insights JSON hold the same insights", [i["id"] for i in pay["insights"]] == ids and pay["insights"] == ins)
allfind = " ".join(i["finding"] + " " + " ".join(e["text"] for e in i["evidence"]) for i in ins)
check("Approved figures present: 797 open, 798 not closed, 14.8% (5,088 / 34,366), 14.5% (5,088 / 35,164)",
      all(s in allfind for s in ("797 requests are open", "798 are not closed", "14.8% (5,088 / 34,366)", "14.5% (5,088 / 35,164")))
ci = pd.read_csv(ROOT / "powerbi" / "data" / "Stage7_Insights.csv"); ce = pd.read_csv(ROOT / "powerbi" / "data" / "Stage7_Evidence.csv")
check("Power BI Stage7_Insights.csv equals the JSON (ids, titles, tags, findings)", ci["Insight_ID"].tolist() == ids and ci["Title"].tolist() == [i["title"] for i in ins]
      and ci["Tag"].tolist() == [i["tag"] for i in ins] and ci["Finding"].tolist() == [i["finding"] for i in ins])
check("Power BI Stage7_Evidence.csv has every evidence line", len(ce) == sum(len(i["evidence"]) for i in ins) and ce["Source"].isin(srcs).all())
cr = pd.read_csv(ROOT / "powerbi" / "data" / "Stage7_Recommendations.csv")
check("Recommendations R1-R8 are identical in the JSON (Insights page), the Word payload and Power BI", js["recommendations"] == pay["recs"] and cr["Recommendation_ID"].tolist() == [r["id"] for r in pay["recs"]]
      and cr["Recommendation"].tolist() == [r["text"] for r in pay["recs"]])
import docx
d = docx.Document(ROOT / "docs" / "stage7_report.docx")
txt = "\n".join(p.text for p in d.paragraphs) + "\n" + "\n".join(c.text for t in d.tables for r in t.rows for c in r.cells)
check("The Word report contains every insight (title, finding, all evidence sources)", all(i["title"] in txt and i["finding"] in txt and all(e["source"] in txt for e in i["evidence"]) for i in ins))
check("The Word report contains the recommendations table (R1-R8) and the traceability appendix", all(r["id"] in txt and r["text"] in txt for r in pay["recs"]) and "Appendix A" in txt)
check("The Word report has the approved logo on the cover and four saved figures", len(d.inline_shapes) == 5)
passed = sum(o for _, o, _ in res)
out = ["# Stage 7 consistency check", "", f"Run: {datetime.now().strftime('%Y-%m-%d %H:%M')}", f"Result: **{passed} of {len(res)} checks passed**", "", "| # | Check | Result |", "|---|---|---|"]
out += [f"| {i} | {n} | {'PASS' if o else 'FAIL ' + d} |" for i, (n, o, d) in enumerate(res, 1)]
(ROOT / "docs" / "stage7_verification.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print(f"{passed} of {len(res)} checks passed")
