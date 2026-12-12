"""Dry run of every FIXORA page against stand-in `streamlit` and `plotly` modules.

Purpose: execute the real page code (data layer, tables, filters, charts' data preparation, HTML builders) and catch
NameError / KeyError / wrong column / bad data-layer call before the first real run.
What it does NOT prove: that the arguments passed to real Streamlit / Plotly calls are valid, or how pages look.
Run from the project root:   python dashboard/tests/dry_run_pages.py
"""
from __future__ import annotations

import contextlib
import re
import runpy
import sys
import types
from pathlib import Path
from unittest import mock

import pandas as pd

DASH = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DASH))


class State(dict):
    __getattr__ = dict.get

    def __setattr__(self, k, v):
        self[k] = v


class Ctx:
    """A column / tab / container: usable in `with`, and exposes the same widget methods as `st`."""
    def __init__(self, stub): self._stub = stub
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def __getattr__(self, name): return getattr(self._stub, name)


class Stub:
    def __init__(self):
        self.reset()

    def reset(self, overrides=None):
        self.session_state = State()
        self.overrides = overrides or {}
        self.calls: dict[str, int] = {}
        self.html: list[str] = []
        self.frames: list[pd.DataFrame] = []
        self.keys: list[str] = []

    def count(self, name):
        self.calls[name] = self.calls.get(name, 0) + 1

    # ---- modules API used by the pages ----
    def set_page_config(self, **kw): self.count("set_page_config")
    def markdown(self, body, unsafe_allow_html=False, **kw):
        self.count("markdown")
        if unsafe_allow_html: self.html.append(body)
    def write(self, *a, **k): self.count("write")
    def caption(self, *a, **k): self.count("caption")
    def info(self, *a, **k): self.count("info")
    def warning(self, *a, **k): self.count("warning")
    def page_link(self, page, **kw): self.count("page_link"); assert hasattr(page, "title") or isinstance(page, str)
    def plotly_chart(self, fig, **kw):
        self.count("plotly_chart"); assert kw.get("key"), "plotly_chart needs a key"; assert kw.get("width") == "stretch"
        self.keys.append(kw["key"])
    def dataframe(self, df, **kw):
        self.count("dataframe"); assert isinstance(df, pd.DataFrame); self.frames.append(df)

    def _widget(self, kind, key, default):
        self.count(kind)
        if key is not None: self.keys.append(key)
        return self.overrides.get(key, default)

    def slider(self, label, lo, hi, value=None, key=None, **kw):
        v = self._widget("slider", key, value if value is not None else lo)
        assert lo <= (v[0] if isinstance(v, tuple) else v) and (v[1] if isinstance(v, tuple) else v) <= hi
        return v
    def multiselect(self, label, options, default=None, key=None, **kw):
        return self._widget("multiselect", key, default or [])
    def selectbox(self, label, options, index=0, format_func=None, key=None, **kw):
        options = list(options)
        if format_func: [format_func(o) for o in options]
        return self._widget("selectbox", key, options[index])
    def radio(self, label, options, key=None, horizontal=False, **kw):
        return self._widget("radio", key, list(options)[0])
    def toggle(self, label, value=False, key=None, **kw):
        return self._widget("toggle", key, value)

    def _ctx(self):
        return Ctx(self)

    def columns(self, spec, **kw):
        n = spec if isinstance(spec, int) else len(spec)
        return [self._ctx() for _ in range(n)]
    def tabs(self, labels): return [self._ctx() for _ in labels]
    def container(self, **kw): return self._ctx()
    def expander(self, *a, **k): return self._ctx()
    sidebar = property(lambda self: self._ctx())

    def Page(self, path, title=None, icon=None, url_path=None, default=False):
        assert (DASH / path).exists(), path
        return types.SimpleNamespace(path=path, title=title, icon=icon, url_path=url_path, default=default)
    def navigation(self, pages, position="sidebar"):
        assert position == "hidden"
        default = [p for p in pages if p.default][0]
        return types.SimpleNamespace(run=lambda: run_page(DASH / default.path))

    def cache_data(self, *a, **k):
        if a and callable(a[0]): return a[0]
        return lambda f: f
    cache_resource = cache_data


ST = Stub()
st_mod = types.ModuleType("streamlit")
for name in dir(ST):
    if not name.startswith("_") and name not in ("reset", "count", "calls", "html", "frames", "overrides"):
        setattr(st_mod, name, getattr(ST, name))
st_mod.session_state = None


def _install():
    st_mod.session_state = ST.session_state
    sys.modules["streamlit"] = st_mod
    plotly = types.ModuleType("plotly"); go = mock.MagicMock(name="plotly.graph_objects")
    plotly.graph_objects = go
    sys.modules["plotly"] = plotly; sys.modules["plotly.graph_objects"] = go


def run_page(path: Path):
    runpy.run_path(str(path), run_name="__main__")


FAILURES: list[str] = []


def case(name: str, path: str, overrides: dict | None = None, expect_plots: int | None = None):
    ST.reset(overrides)
    st_mod.session_state = ST.session_state
    ST.session_state["pages"] = {k: types.SimpleNamespace(title=k) for k in ("home", "overview", "analysis", "maps", "data-mining", "insights", "about")}
    try:
        run_page(DASH / path)
        bad = [h[:80] for h in ST.html if re.search(r"\n\s*\n", h) or re.search(r"\n {4,}\S", h)]
        if bad:
            raise AssertionError(f"HTML with blank lines/indentation: {bad[:2]}")
        dup = sorted({k for k in ST.keys if ST.keys.count(k) > 1})
        if dup:
            raise AssertionError(f"duplicate widget/chart keys on one page: {dup}")
        if expect_plots is not None and ST.calls.get("plotly_chart", 0) < expect_plots:
            raise AssertionError(f"expected at least {expect_plots} charts, got {ST.calls.get('plotly_chart', 0)}")
        print(f"PASS  {name:<52} charts={ST.calls.get('plotly_chart', 0):<3} tables={ST.calls.get('dataframe', 0):<3} html_blocks={len(ST.html)}")
    except Exception as e:  # noqa: BLE001
        import traceback
        FAILURES.append(name)
        print(f"FAIL  {name}: {type(e).__name__}: {e}")
        traceback.print_exc(limit=3)


if __name__ == "__main__":
    _install()
    case("app.py (navigation, sidebar, top bar, Home page)", "app.py", expect_plots=2)
    case("Home", "views/home.py", expect_plots=2)
    case("Home without page links (direct run)", "views/home.py", expect_plots=2)
    case("Overview, whole month", "views/overview.py", expect_plots=6)
    case("Overview, days 5-20", "views/overview.py", {"days_overview": (5, 20)}, 6)
    case("Overview, one day", "views/overview.py", {"days_overview": (9, 9)}, 6)
    case("Analysis, whole month (Slice)", "views/analysis.py", expect_plots=10)
    case("Analysis, days 10-25", "views/analysis.py", {"days_analysis": (10, 25)}, 10)
    case("Analysis, 3 days", "views/analysis.py", {"days_analysis": (3, 5)}, 8)
    for op in ("Dice", "Roll-up", "Drill-down", "Pivot"):
        case(f"Analysis, OLAP {op}", "views/analysis.py", {"olap_op": op})
    case("Analysis, OLAP roll-up Time/Location", "views/analysis.py", {"olap_op": "Roll-up", "ru_h": "Location", "ru_l": "Incident_Zip"})
    case("Analysis, OLAP drill-down Location", "views/analysis.py", {"olap_op": "Drill-down", "dr_h": "Location", "dr_Location_0": "Brooklyn"})
    case("Analysis, OLAP pivot agency x weekday", "views/analysis.py", {"olap_op": "Pivot", "pv_r": "Agency", "pv_c": "Weekday", "pv_m": "avg_days"})
    case("Analysis, matrix measure delayed", "views/analysis.py", {"matrix_measure": "Delayed over 7 days (%)"})
    case("Maps, whole month", "views/maps.py", expect_plots=1)
    case("Maps, filters (category, borough, ZIP, days)", "views/maps.py",
         {"days_maps": (3, 12), "mp_cat": ["Street Light Condition"], "mp_bor": ["Brooklyn"], "mp_zip": ["11220"], "mp_base": "Offline"})
    case("Maps, hotspot selected", "views/maps.py", {"mp_hs": 9})
    case("Maps, filters with no hotspot", "views/maps.py", {"mp_cat": ["Street Light Condition"], "mp_bor": ["Manhattan"]})
    case("Data Mining, strong rules", "views/data_mining.py", expect_plots=5)
    case("Data Mining, all rules", "views/data_mining.py", {"dm_rules_all": True})
    case("Insights (Stage 7 content)", "views/insights.py")
    case("About", "views/about.py")
    print(f"\n{'ALL PAGES RAN' if not FAILURES else 'FAILED: ' + ', '.join(FAILURES)}")
    sys.exit(1 if FAILURES else 0)
