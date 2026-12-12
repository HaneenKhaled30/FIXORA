"""Home: hero with separate image slots, key figures with daily curves, categories and hotspots, and links to the other pages."""
import streamlit as st

import fixora_charts as C
import fixora_data as D
import fixora_html as H
import fixora_ui as U

p = D.period()
k = D.kpis()
curve_label = f"Daily \u00b7 {p['label']}"


def curve(kpi: str):
    c = D.daily_curve(kpi)
    return (c["value"].tolist(), curve_label) if c is not None else (None, "")


c1, l1 = curve("k1"); c4, l4 = curve("k4"); c5, l5 = curve("k5"); c8, l8 = curve("k8")

# --- hero (texts approved in D24) ---------------------------------------------------------------
U.show(H.hero("Welcome to", "Smarter Insights. A Better City.", "Analyzing Urban Issues for a More Livable Community"))

# --- key figures ---------------------------------------------------------------------------------
U.show(H.section("Key figures", f"All requests created in {p['label']}"))
U.show(H.tiles(
    H.kpi_tile("total", "warning", f"{k['k1']:,}", "Total Issues", curve=c1, curve_label=l1),
    H.kpi_tile("resolution", "check", f"{k['k4']:.2f}%", "Resolution Rate", curve=c4, curve_label=l4),
    H.kpi_tile("time", "clock", f"{k['k5']:.2f} Days", "Avg. Resolution Time",
               sub=f"Median: {k['median_days']:.1f} days", curve=c5, curve_label=l5),
    H.kpi_tile("recurring", "cycle", f"{k['k8_pct']:.2f}%", "Recurring Issues", curve=c8, curve_label=l8),
))
U.source("kpis")

# --- categories and hotspots ---------------------------------------------------------------------
U.show(H.section("Categories and hotspots"))
left, right = st.columns([1.05, 1])
with left:
    with U.card():
        U.show(H.card_title("Issues by Category"))
        dist = D.distribution("Category_Name")
        a, b = st.columns([1, 1.1])
        with a:
            U.plot(C.category_donut(dist), "home_donut")
        with b:
            U.show(H.legend([(H.CATEGORY_COLORS[r.Category_Name], r.Category_Short, f"{r.share_pct:.1f}%")
                             for r in dist.itertuples()]))
        U.source("category_distribution")
with right:
    with U.card():
        U.show(H.card_title("City Hotspots", "pin"))
        style, msg = U.basemap_style("Auto")
        pts = D.map_points()
        U.plot(C.city_map(pts, None, map_style=style, height=300, weighted=True, radius=12, show_hotspots=False), "home_map")
        st.caption(f"Density of {len(pts):,} requests with coordinates (yellow = lower, red = higher). {msg}")
        U.source("map_heatmap")

# --- explore -------------------------------------------------------------------------------------
U.show(H.section("Explore FIXORA", "Where to look next"))
EXPLORE = [
    ("overview", "Overview", "Indicators K1-K10 and the four agencies compared.", "bars"),
    ("analysis", "Analysis", "Time patterns, delay, recurrence and OLAP tools.", "cycle"),
    ("maps", "Maps", "Request density and the saved DBSCAN hotspots.", "pin"),
    ("data-mining", "Data Mining", "Saved Stage 5 models, risk segments and rules.", "check"),
    ("insights", "Insights", "Findings and recommendations from Stage 7.", "warning"),
]
pages = st.session_state.get("pages", {})
for col, (key, title, text, ico) in zip(st.columns(len(EXPLORE)), EXPLORE):
    with col:
        with U.card():
            U.show(H.explore_card(title, text, ico))
            if key in pages:
                st.page_link(pages[key], label=f"Open {title}")

U.show(H.footer("Better Understanding. <span>Smarter Urban Decisions.</span>"))
