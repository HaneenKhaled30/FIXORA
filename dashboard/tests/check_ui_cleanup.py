"""Lightweight checks for the UI cleanup: no visible Source lines or file paths from the sources registry, the removed
subtitles/paragraphs are gone, sidebar items appear once (no icon ligatures, icons not hit by the font rule), pages still run.
Run from the project root:  python dashboard/tests/check_ui_cleanup.py   (stand-in Streamlit/Plotly, as in dry_run_pages.py)"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dry_run_pages as R   # noqa: E402

texts: list[str] = []
for name in ("markdown", "write", "caption", "info", "warning"):
    orig = getattr(R.ST, name)
    def make(orig=orig):
        def wrapper(body=None, *a, **k):
            texts.append(str(body)); return orig(body, *a, **k)
        return wrapper
    setattr(R.ST, name, make())
    setattr(R.st_mod, name, getattr(R.ST, name))
links: list[dict] = []
_pl = R.ST.page_link
def page_link(page, **kw):
    links.append(dict(label=kw.get("label"), icon=kw.get("icon"), page_icon=getattr(page, "icon", None))); return _pl(page, **kw)
R.ST.page_link = page_link; R.st_mod.page_link = page_link
R._install()

import fixora_html as H   # noqa: E402  (after _install so the stand-in streamlit is in place)

REMOVED = ["Indicators K1-K10 and how requests are distributed",
           "Stage 4 findings by time, resolution time, delay and recurrence, and interactive OLAP tools",
           "Results saved in Stage 5: classification, risk segments, hotspots and association rules",
           "Everything on this page is read from the files saved in Stage 5",
           "Business insights and recommendations from Stage 7, each tied to its source files",
           "insights from the saved Stage 1-5 results", "Every number is read from a project file and each insight lists its source files",
           "Recommendations are proposals for review: the data hold no cost"]
res = []
def check(n, ok, d=""):
    res.append(ok); print(("PASS  " if ok else "FAIL  ") + n + (f"  [{d}]" if d and not ok else ""))

before = dict(l.rsplit(" charts=", 1)[0:2] for l in []) if False else {}
bad_src, bad_removed, counts = [], [], {}
cases = [("app.py", None), ("views/home.py", None), ("views/overview.py", None), ("views/analysis.py", None), ("views/maps.py", None),
         ("views/data_mining.py", None), ("views/insights.py", None), ("views/about.py", None)]
for path, ov in cases:
    texts.clear(); links.clear()
    R.ST.reset(ov); R.st_mod.session_state = R.ST.session_state
    R.ST.session_state["pages"] = {k: R.types.SimpleNamespace(title=k, icon=None) for k in ("home", "overview", "analysis", "maps", "data-mining", "insights", "about")}
    R.run_page(R.DASH / path)
    joined = "\n".join(t for t in texts if not t.lstrip().startswith("<style"))   # the CSS block itself is not page text
    PAT = r"Source:|database/|reports/|mining_features|\.csv\b|\.sqlite\b|\.sql\b|docs/stage7"
    hit = re.search(PAT, joined)
    if hit:
        bad_src.append((path, hit.group(0)))
    bad_removed += [(path, r) for r in REMOVED if r in joined]
    counts[path] = (R.ST.calls.get("plotly_chart", 0), R.ST.calls.get("dataframe", 0))
    if path == "app.py":
        nav = list(links)[:7]   # the seven sidebar items (Home adds its own "Open ..." links afterwards)
check("No visible 'Source:' line or project file path on any of the 8 page runs", not bad_src, str(bad_src))
check("All removed subtitles and explanatory paragraphs are gone", not bad_removed, str(bad_removed))
check("Sidebar: seven links, each label once, no icon passed to the links or the pages", len(nav) == 7 and len({l['label'] for l in nav}) == 7 and all(l["icon"] is None and l["page_icon"] is None for l in nav), str(nav))
css = H.css()
check("Font rule no longer reaches Streamlit icon elements (icon names cannot show as text)", ':not([data-testid="stIconMaterial"])' in css and 'material-symbols' in css)
cards = H.insight_card({"id": "I-1", "title": "T", "finding": "F", "tag": "Verified", "evidence": [{"text": "x", "source": "reports/a.csv"}]})
check("Insight cards no longer print file paths", "reports/a.csv" not in cards and "fx-source\">Source" not in cards)
print("charts/tables per page:", counts)
before = {}
for line in open("/tmp/dry_before.txt"):
    m = re.match(r"PASS (.+?) charts=(\d+) tables=(\d+)", line)
    if m: before[m.group(1).strip()] = (int(m.group(2)), int(m.group(3)))
sys.exit(0 if all(res) else 1)
