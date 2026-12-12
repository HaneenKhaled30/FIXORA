r"""Integrity check of the dashboard folder before launching. Needs only Python (standard library).
Run from the project root:   python dashboard\tests\check_dashboard_integrity.py
Checks: every page file named in app.py exists; every local module that a file imports exists; required assets and
configuration exist; the project data the dashboard reads (in the folder above 'dashboard') are present."""
import ast
import re
import sys
from pathlib import Path

DASH = Path(__file__).resolve().parents[1]
ROOT = DASH.parent
problems, ok = [], []


def check(name, good, detail=""):
    (ok if good else problems).append(name + (f"  -> {detail}" if detail and not good else ""))
    print(("PASS  " if good else "FAIL  ") + name + (f"  -> {detail}" if detail and not good else ""))


app_src = (DASH / "app.py").read_text(encoding="utf-8")
files = re.findall(r'\("[a-z\-]+",\s*"([a-z_]+\.py)"', app_src)
check("app.py lists seven page files", len(files) == 7, str(files))
missing = [f for f in files if not (DASH / "views" / f).exists()]
check("Every page file named in app.py exists in dashboard/views/", not missing, "missing: " + ", ".join(missing))
extra = sorted(p.name for p in (DASH / "views").glob("*.py") if p.name not in files)
check("No unexpected file in dashboard/views/", not extra, str(extra))

local_modules = {p.stem for p in DASH.glob("*.py")}
bad_imports = []
for f in list(DASH.glob("*.py")) + list((DASH / "views").glob("*.py")):
    tree = ast.parse(f.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        names = [a.name.split(".")[0] for a in node.names] if isinstance(node, ast.Import) else ([node.module.split(".")[0]] if isinstance(node, ast.ImportFrom) and node.module and node.level == 0 else [])
        for n in names:
            if n.startswith("fixora_") or n == "sources":
                if n not in local_modules:
                    bad_imports.append(f"{f.name}: {n}")
check("Every local module imported by the dashboard files exists", not bad_imports, str(bad_imports))

assets = ["assets/fixora_monogram.png", "assets/fixora_logo_full.png", "assets/favicon_64.png", "assets/favicon.ico", "assets/hero_skyline.svg", "assets/footer_skyline.svg",
          "assets/about_footer_city.svg", "assets/hero/hero_background.jpg", "assets/hero/tile_roads.jpeg", "assets/hero/tile_sanitation.jpg", "assets/hero/tile_lighting.jpeg",
          ".streamlit/config.toml", "requirements.txt", "sources.py", "run_fixora.ps1"]
miss_a = [a for a in assets if not (DASH / a).exists()]
check(f"All {len(assets)} assets and configuration files exist", not miss_a, str(miss_a))

data = ["database/fixora_dw.sqlite", "database/kpi_validation_queries.sql", "data/mining/mining_features.csv", "reports/stage4/statistical_tests.csv",
        "reports/stage4/resolution_by_category_name.csv", "reports/stage5/spatial_hotspots_dbscan.csv", "reports/stage5/classification_model_comparison.csv",
        "reports/stage5/association_rules_strong.csv", "figures/stage4/02_time_patterns.png", "figures/stage5/03_dbscan_hotspots.png", "docs/stage7_insights.json"]
miss_d = [d for d in data if not (ROOT / d).exists()]
check(f"The project data the dashboard reads exist next to the dashboard folder ({ROOT})", not miss_d, str(miss_d))
print(f"\n{len(ok)} passed, {len(problems)} failed")
sys.exit(1 if problems else 0)
