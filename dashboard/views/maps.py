"""Maps: one interactive map with a density layer (all located requests) and saved DBSCAN hotspot markers."""
import streamlit as st

import fixora_charts as C
import fixora_data as D
import fixora_html as H
import fixora_ui as U

p = D.period()
A = D.analysis_table()
U.show(H.section("Maps", "Where requests concentrate: density of requests and the DBSCAN hotspots saved in Stage 5"))

d1, d2 = U.day_filter("maps")
f1, f2, f3, f4 = st.columns([1.3, 1, 1, 0.8])
cats = f1.multiselect("Issue Category", sorted(A["Category_Name"].unique()), default=[], key="mp_cat", placeholder="All categories")
bors = f2.multiselect("Borough", [b for b in D.BOROUGH_ORDER if b in set(A["Borough_Name"])], default=[], key="mp_bor", placeholder="All boroughs")
zips = f3.multiselect("Incident_Zip", sorted(z for z in A["Incident_Zip"].dropna().unique() if str(z).isdigit()), default=[], key="mp_zip", placeholder="All ZIP codes")
basemap_choice = f4.radio("Basemap", ["Auto", "Online", "Offline"], key="mp_base")
style, base_msg = U.basemap_style(basemap_choice)

pts = D.map_points(d1, d2, cats, bors, zips)
hs = D.hotspots(cats, bors)
cov = D.location_coverage(d1, d2)

U.note("<b>How the filters work.</b> The density layer follows all four filters (days, category, borough, ZIP). "
       "Hotspot markers follow <b>category</b> (their saved main category) and <b>borough</b> (their saved borough) only. "
       "The <b>day</b> and <b>ZIP</b> filters change the density layer only: hotspot properties are the full "
       f"{p['label']} results saved in Stage 5, and no ZIP is saved for a hotspot.")

selected = None
if len(hs):
    labels = {int(r.Cluster): f"Hotspot {int(r.Cluster)} \u00b7 {r.borough} \u00b7 {r.category_short} \u00b7 {int(r.requests):,} requests" for r in hs.itertuples()}
    options = ["(none)"] + list(labels)
    choice = st.selectbox("Hotspot details", options, format_func=lambda o: o if o == "(none)" else labels[o], key="mp_hs")
    if choice != "(none)":
        selected = hs[hs["Cluster"] == choice].iloc[0]

with U.card():
    U.plot(C.city_map(pts, hs, map_style=style, height=580, selected=selected), "maps_main")
    st.caption(f"{len(pts):,} requests in the density layer \u00b7 {len(hs)} hotspot markers \u00b7 {base_msg}")

if selected is not None:
    U.show(H.stat_cards([
        dict(k="Hotspot", v=f"#{int(selected['Cluster'])}", l=f"{selected['borough']}", d=f"Median resolution: {selected['median_days']:.2f} days"),
        dict(k="Number of Requests", v=f"{int(selected['requests']):,}", l="Requests in the hotspot"),
        dict(k="Primary Issue Category", v=selected["category_short"], l=selected["main_category"],
             d=f"{selected['main_category_share_pct']:.1f}% of the hotspot \u00b7 mostly {selected['main_complaint']}"),
        dict(k="Recurrence Percentage", v=f"{selected['pct_recurring']:.1f}%", l="Recurring requests in the hotspot"),
    ]))

U.note("<b>DBSCAN settings (Stage 5):</b> 150 m radius, at least 25 requests. The hotspots were not re-computed here. "
       f"<b>{cov['missing_pct']}%</b> of requests ({cov['total'] - cov['with_coordinates']:,} of {cov['total']:,} in the selected days) have no coordinates, "
       "so they do not appear on the map.")
if len(hs):
    table = hs[["Cluster", "borough", "category_short", "main_category", "main_complaint", "requests", "pct_recurring", "median_days"]].rename(columns={
        "borough": "Borough", "category_short": "Category", "main_category": "Primary Issue Category (full name)", "main_complaint": "Main complaint",
        "requests": "Number of Requests", "pct_recurring": "Recurrence %", "median_days": "Median days"})
    U.table(table)
else:
    st.info("No hotspot matches the selected category and borough.")
U.source("map_heatmap")
U.source("map_hotspots")
U.saved_figure(5, "03_dbscan_hotspots.png", "Saved Stage 5 figure: DBSCAN hotspots (whole month)")
