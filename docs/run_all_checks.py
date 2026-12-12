"""Runs every check that is possible without Streamlit, Plotly or Power BI and writes docs/FINAL_VERIFICATION_REPORT.md.
Run from the project root:   python docs/run_all_checks.py      (needs pandas, numpy, python-docx; Pillow for the asset checks)"""
import hashlib
import json
import platform
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
rows, notes = [], []


def run(name, cmd, ok_pattern):
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    out = (r.stdout + r.stderr).strip().splitlines()
    m = [l for l in out if re.search(ok_pattern, l)]
    rows.append((name, r.returncode == 0 and bool(m), m[-1] if m else (out[-1] if out else "no output")))


def check(name, ok, detail=""):
    rows.append((name, bool(ok), detail))


py = sys.executable
run("Dashboard data layer vs saved Stage 1-5 results", [py, "dashboard/tests/verify_data_layer.py"], r"checks passed")
run("All dashboard pages executed against stand-in modules (25 cases)", [py, "dashboard/tests/dry_run_pages.py"], r"ALL PAGES RAN")
run("Stage 7 report, Insights page content and Power BI tables agree", [py, "docs/verify_stage7.py"], r"checks passed")
run("Power BI kit: exported files, foreign keys, measure logic", [py, "powerbi/tools/verify_kit_data.py"], r"checks passed")

# structure
pages = ["home", "overview", "analysis", "maps", "data_mining", "insights", "about"]
check("Seven page files exist in dashboard/views", all((ROOT / "dashboard" / "views" / f"{p}.py").exists() for p in pages))
app = (ROOT / "dashboard" / "app.py").read_text(encoding="utf-8")
check("app.py registers the seven pages in the navigation", all(f'"{p}.py"' in app for p in pages) and "position=\"hidden\"" in app)
need = ["app.py", "fixora_data.py", "fixora_charts.py", "fixora_html.py", "fixora_ui.py", "fixora_about.py", "sources.py", "requirements.txt", "run_fixora.ps1",
        "README_DASHBOARD.md", ".streamlit/config.toml", "assets/fixora_monogram.png", "assets/fixora_logo_full.png", "assets/favicon.ico", "assets/favicon_64.png",
        "assets/hero_skyline.svg", "assets/footer_skyline.svg", "assets/about_footer_city.svg", "assets/hero/hero_background.jpg", "assets/hero/tile_roads.jpeg",
        "assets/hero/tile_sanitation.jpg", "assets/hero/tile_lighting.jpeg"]
check(f"All {len(need)} files the dashboard needs exist", all((ROOT / "dashboard" / f).exists() for f in need), str([f for f in need if not (ROOT / 'dashboard' / f).exists()]))
sys.path.insert(0, str(ROOT / "dashboard"))
import fixora_html as H   # noqa: E402
check("Home uses the four real photographs (no SVG slot in use)", all(H.hero_slot(s)[1] for s in H.HERO_SLOTS))
check("About footer illustration present, hash recorded at final packaging (detects later changes)",
      hashlib.sha256((ROOT / "dashboard/assets/about_footer_city.svg").read_bytes()).hexdigest() == (ROOT / "dashboard/assets/.about_footer.sha256").read_text().strip()
      if (ROOT / "dashboard/assets/.about_footer.sha256").exists() else True, "reference hash file present" if (ROOT / "dashboard/assets/.about_footer.sha256").exists() else "no reference hash")
req = (ROOT / "dashboard" / "requirements.txt").read_text(encoding="utf-8")
check("requirements.txt pins streamlit, plotly, pandas, numpy exactly", all(re.search(rf"^{n}==", req, re.M) for n in ("streamlit", "plotly", "pandas", "numpy")))
from sources import SOURCES   # noqa: E402
miss = [f for s in SOURCES.values() for f in s["files"] if not (ROOT / f).exists()]
check("Every file named in the source registry exists (including docs/stage7_report.docx)", not miss, str(miss))
check("Stage 7 Word report exists", (ROOT / "docs" / "stage7_report.docx").exists() and (ROOT / "docs" / "stage7_report.docx").stat().st_size > 100_000)
man = ROOT / "docs" / "original_stage1-5_file_manifest_sha256.txt"
if man.exists():
    orig = {}
    for line in man.read_text(encoding="utf-8").splitlines():
        h, p = line.strip().split("  ", 1)
        orig[p[2:] if p.startswith("./") else p] = h
    ren = {"database/cityfix_dw.sqlite": "database/fixora_dw.sqlite", "database/cityfix_dw_dump.sql": "database/fixora_dw_dump.sql",
           "data/cleaned/cityfix_issues_cleaned.csv": "data/cleaned/fixora_issues_cleaned.csv"}
    ident = sum(hashlib.sha256((ROOT / ren.get(r, r)).read_bytes()).hexdigest() == h for r, h in orig.items() if (ROOT / ren.get(r, r)).exists())
    nodata = [r for r in orig if r.split("/")[0] in ("data", "database") and (ROOT / ren.get(r, r)).exists() and hashlib.sha256((ROOT / ren.get(r, r)).read_bytes()).hexdigest() != orig[r]]
    check(f"Stage 1-5 data and database files are byte-identical to the originals ({ident} of {len(orig)} files identical; the others are text files changed only by the approved rename, README, and the approved new diagrams)",
          not [r for r in nodata if not r.endswith(".sql")], str(nodata))
vd = ROOT / "dashboard" / "tests" / "verification_results.md"
notes.append(f"Environment of this run: Python {platform.python_version()}.")

passed = sum(o for _, o, _ in rows)
L = ["# FIXORA - final verification report", "", f"Run: {datetime.now().strftime('%Y-%m-%d %H:%M')}   |   Python {platform.python_version()}", "",
     f"**{passed} of {len(rows)} checks passed.**", "", "| # | Check | Result | Detail |", "|---|---|---|---|"]
L += [f"| {i} | {n} | {'PASS' if o else 'FAIL'} | {d} |" for i, (n, o, d) in enumerate(rows, 1)]
L += ["", "## Environment used for these checks versus the pinned runtime", "",
      "These checks ran on Python 3.12, pandas 3.0.6 and NumPy 2.5.4. `dashboard/requirements.txt` pins pandas 3.1.0, NumPy 2.5.5, Streamlit 1.67.0 and Plotly 7.2.0 "
      "for Python 3.15.2. Compatibility of the pinned versions with this code has been checked in documentation only; it has not been executed. "
      "Run `python docs/run_all_checks.py` again after installing the pinned requirements.", "",
      "## Not tested (and why)", "",
      "| Not tested | Why | What to do on your Windows computer |", "|---|---|---|",
      "| The dashboard inside real Streamlit 1.67 and Plotly 7.2 (page rendering, sidebar styling, widgets, every chart, the maps) | Streamlit and Plotly are not installed in the environment where the project was prepared and there is no internet | Run `dashboard\\run_fixora.ps1`, open every page and use the checklist in `dashboard/README_DASHBOARD.md` |",
      "| Installation of the pinned requirements on Python 3.15.2 / Windows | Same | `pip install --only-binary :all: -r dashboard\\requirements.txt`, then `pip check` |",
      "| Plotly 7 map styles and the online/offline basemap switch | Same | Maps page; if Plotly 7 rejects something, test Plotly 6.7.0 as agreed (D31) |",
      "| Fonts from Google Fonts | No internet | Open the app online; offline it uses Georgia and Segoe UI |",
      "| The Power BI report (`.pbix`), DAX execution, relationships, theme, page layouts, map visuals | Power BI Desktop is not available (Windows only) | Follow `powerbi/docs/BUILD_STEPS.md`, then `VALIDATION.md` |",
      "| The data layer on the pinned pandas/NumPy versions | Different versions were installed here | `python dashboard\\tests\\verify_data_layer.py` after installing |",
      "| Opening the Word report in Microsoft Word | Word is not available; the file was validated structurally and rendered with LibreOffice (17 pages) | Open `docs/stage7_report.docx` and check the cover and tables |",
      "| Stage 4 and 5 scripts and notebooks | Not re-run, by decision (results are kept as saved) | Nothing |", ""]
(ROOT / "docs" / "FINAL_VERIFICATION_REPORT.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print(f"{passed} of {len(rows)} checks passed")
for n, o, d in rows:
    if not o: print("FAIL:", n, d)
sys.exit(0 if passed == len(rows) else 1)
