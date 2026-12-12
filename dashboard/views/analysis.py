"""Analysis: Stage 4 time patterns, resolution time, delay, recurrence, statistical tests, plus the five OLAP tools."""
import pandas as pd
import streamlit as st

import fixora_charts as C
import fixora_data as D
import fixora_html as H
import fixora_ui as U

p = D.period()
U.show(H.section("Analysis"))
d1, d2 = U.day_filter("analysis")
df = D.days_filter(D.analysis_table(), d1, d2)
st.caption(f"Showing requests created: {U.day_caption(d1, d2)} \u00b7 {len(df):,} requests")

tabs = st.tabs(["Time patterns", "Resolution time", "Delay", "Recurrence", "Statistical tests", "OLAP tools"])

# ---------------------------------------------------------------------------------------------- time patterns
with tabs[0]:
    hc = D.hourly_counts(d1, d2)
    peak = hc.loc[hc["requests"].idxmax()]
    business = hc.loc[7:16, "requests"].sum()
    U.note(f"Peak hour: <b>{int(peak['Report_Hour']):02d}:00</b> with {int(peak['requests']):,} requests. "
           f"<b>{100 * business / max(hc['requests'].sum(), 1):.1f}%</b> of requests are created between 07:00 and 16:59.")
    c1, c2 = st.columns(2)
    with c1:
        with U.card():
            U.show(H.card_title("Requests by hour of day", "bars"))
            hc["Hour"] = hc["Report_Hour"].map(lambda h: f"{h:02d}")
            U.plot(C.vbar(hc, "Hour", "requests", highlight_max=True, y_title="Requests", x_title="Hour of day", height=320, text_fmt="{:,.0f}"), "an_hour")
    with c2:
        with U.card():
            U.show(H.card_title("Average requests per day, by weekday", "bars"))
            wa = D.weekday_average(d1, d2)
            U.plot(C.vbar(wa, "Day_Name", "avg_requests_per_day", highlight_max=True, y_title="Average requests per day", height=320, text_fmt="{:,.0f}"), "an_weekday")
    with U.card():
        U.show(H.card_title("Requests created per day", "bars"))
        dc = D.daily_counts(d1, d2)
        dc["Day"] = dc["Report_Date"].dt.strftime("%d %b")
        U.plot(C.line(dc, "Day", "requests", y_title="Requests"), "an_daily")
    U.source("time_patterns")
    U.saved_figure(4, "02_time_patterns.png", "Saved Stage 4 figure: time patterns (whole month)")

# ---------------------------------------------------------------------------------------------- resolution time
with tabs[1]:
    ds = D.duration_summary(d1, d2)
    if ds["closed_n"] == 0:
        st.info("No closed requests in the selected days.")
    else:
        U.show(H.stat_cards([
            dict(k="Closed", v=f"{ds['closed_n']:,}", l="Closed requests with a resolution time"),
            dict(k="Median", v=f"{ds['median_hours']:.1f} h", l="Median resolution time", d=f"Mean: {ds['mean_hours']:,.1f} h"),
            dict(k="Same minute", v=f"{ds['same_minute']:,}", l="Closed in the same minute as created", d=f"{ds['same_minute_pct']}% of closed"),
            dict(k="Over 7 days", v=f"{ds['over_7d']:,}", l="Resolution time over 7 days", d=f"{ds['over_7d_pct']}% of closed"),
            dict(k="Over 30 / 90 days", v=f"{ds['over_30d']:,} / {ds['over_90d']:,}", l="Very long resolution times"),
        ]))
        c1, c2 = st.columns(2)
        with c1:
            with U.card():
                U.show(H.card_title("Resolution time bands", "bars"))
                bands = D.duration_bands(d1, d2)
                U.plot(C.vbar(bands, "band", "requests", y_title="Closed requests", height=330, text_fmt="{:,.0f}"), "an_bands")
        with c2:
            with U.card():
                U.show(H.card_title("Distribution (log scale)", "bars"))
                U.plot(C.duration_histogram(D.duration_histogram_values(d1, d2)), "an_hist")
        pct = pd.DataFrame({"Percentile": [f"P{q}" for q in ds["percentiles"]], "Hours": list(ds["percentiles"].values())})
        pct["Days"] = (pct["Hours"] / 24).round(2)
        U.table(pct)
        U.note("The distribution is strongly right-skewed: a small number of very long cases raises the average well above the median.")
    U.source("duration_distribution")
    U.saved_figure(4, "03_resolution_time_distribution.png", "Saved Stage 4 figure: resolution time distribution (whole month)")

# ---------------------------------------------------------------------------------------------- delay
with tabs[2]:
    U.note("Delay = closed requests whose resolution time exceeds 7 days (168 hours). The 7-day threshold is a team-defined analytical choice, not an official target.")
    c1, c2, c3 = st.columns(3)
    for col, dim, label, key in ((c1, "Category_Name", "category", "cat"), (c2, "Department_Code", "agency", "dep"), (c3, "Borough_Name", "borough", "bor")):
        with col:
            with U.card():
                U.show(H.card_title(f"Delayed over 7 days by {label}"))
                t = D.resolution_by(dim, d1, d2).sort_values("pct_delayed_7d", ascending=False)
                if dim == "Category_Name":
                    t["Short"] = t[dim].map(D.CATEGORY_SHORT)
                    U.plot(C.hbar(t, "Short", "pct_delayed_7d", full_label=dim, color_by_category=True, text_fmt="{:.1f}", suffix="%", x_title="Delayed over 7 days (%)", height=300), f"an_delay_{key}")
                else:
                    U.plot(C.hbar(t, dim, "pct_delayed_7d", text_fmt="{:.1f}", suffix="%", x_title="Delayed over 7 days (%)", height=300), f"an_delay_{key}")
    detail = st.selectbox("Detailed table", ["Category", "Agency", "Borough"], key="delay_table")
    dim = {"Category": "Category_Name", "Agency": "Department_Code", "Borough": "Borough_Name"}[detail]
    U.table(D.resolution_by(dim, d1, d2).sort_values("pct_delayed_7d", ascending=False).rename(columns={
        dim: detail, "closed": "Closed", "mean_days": "Mean days", "median_days": "Median days", "p90_days": "P90 days", "pct_delayed_7d": "Delayed over 7 days %"}))
    st.caption("For the whole month this table equals the saved Stage 4 file for the same breakdown.")
    dt = D.delay_by_time(d1, d2)
    c1, c2 = st.columns(2)
    with c1:
        with U.card():
            U.show(H.card_title("Delay by time of day"))
            U.plot(C.vbar(dt["hour_band"], "Hour_Band", "pct_delayed", text_fmt="{:.1f}", suffix="%", y_title="Delayed over 7 days (%)", height=290), "an_delay_band")
    with c2:
        with U.card():
            U.show(H.card_title("Delay by weekday"))
            U.plot(C.vbar(dt["weekday"], "Day_Name", "pct_delayed", text_fmt="{:.1f}", suffix="%", y_title="Delayed over 7 days (%)", height=290), "an_delay_wd")
    with U.card():
        U.show(H.card_title("Category x borough"))
        measure = st.radio("Measure", ["Median days", "Delayed over 7 days (%)"], horizontal=True, key="matrix_measure")
        m = D.category_borough_matrix("median_days" if measure == "Median days" else "pct_delayed", d1, d2)
        m.index = [D.CATEGORY_SHORT.get(i, i) for i in m.index]
        U.plot(C.matrix_heatmap(m, suffix="" if measure == "Median days" else "%", title="days" if measure == "Median days" else "%"), "an_matrix")
        st.caption("Closed requests only; the Unspecified borough is excluded.")
    U.source("delay_analysis")
    U.saved_figure(4, "04_resolution_by_category_agency_borough.png", "Saved Stage 4 figure: resolution by category, agency and borough (whole month)")

# ---------------------------------------------------------------------------------------------- recurrence
with tabs[3]:
    ro = D.recurrence_overall(d1, d2)
    U.note(f"Recurring = a request of the same category at the same grid cell (about 100 m) was closed in the 30 days before it. "
           f"Known locations only: <b>{ro['n']:,}</b> requests, <b>{ro['pct']}%</b> recurring.")
    _daily = D.daily_curve("k8")
    if _daily is not None and (d1, d2) == (p["min_day"], p["max_day"]):
        U.note(f"<b>Reading note [Interpretation].</b> The daily recurrence rate rises from {_daily['value'].iloc[0]:.1f}% on the first day to "
               f"{_daily['value'].iloc[-1]:.1f}% on the last. At least part of this comes from the 30-day look-back, which has no earlier history at "
               "the start of the month, so compare categories and boroughs rather than days (see insight I-12).", "warn")
    c1, c2 = st.columns(2)
    with c1:
        with U.card():
            U.show(H.card_title("Recurring requests by category"))
            r = D.recurrence_by("Category_Name", d1, d2)
            r["Short"] = r["Category_Name"].map(D.CATEGORY_SHORT)
            U.plot(C.hbar(r, "Short", "recurring_pct", full_label="Category_Name", color_by_category=True, text_fmt="{:.1f}", suffix="%", x_title="Recurring (%)", height=320), "an_rec_cat")
    with c2:
        with U.card():
            U.show(H.card_title("Recurring requests by borough"))
            rb = D.recurrence_by("Borough_Name", d1, d2)
            U.plot(C.hbar(rb, "Borough_Name", "recurring_pct", text_fmt="{:.1f}", suffix="%", x_title="Recurring (%)", height=320), "an_rec_bor")
    with U.card():
        U.show(H.card_title("Share of requests still open, by category"))
        o = D.open_share_by("Category_Name", d1, d2)
        o["Short"] = o["Category_Name"].map(D.CATEGORY_SHORT)
        U.plot(C.hbar(o, "Short", "pct_open", full_label="Category_Name", color_by_category=True, text_fmt="{:.2f}", suffix="%", x_title="Open (%)", height=320), "an_open")
    U.source("recurrence")
    U.saved_figure(4, "07_open_and_recurring.png", "Saved Stage 4 figure: still-open and recurring requests (whole month)")

# ---------------------------------------------------------------------------------------------- statistical tests
with tabs[4]:
    U.note("These are the saved Stage 4 results for the whole month. They are shown as produced and do not change with the day filter.")
    U.table(D.statistical_tests())
    U.note("Complaint type, descriptor and ZIP have many levels, which inflates association measures such as Cramer's V. Read these results as a ranking of strength, not as exact effect sizes.", "warn")
    U.source("statistical_tests")

# ---------------------------------------------------------------------------------------------- OLAP tools
PRETTY = {"requests": "Requests", "closed": "Closed", "resolution_pct": "Resolution %", "avg_days": "Avg days"}


def prettify(t: pd.DataFrame) -> pd.DataFrame:
    return t.rename(columns=PRETTY)


with tabs[5]:
    U.note("OLAP tools use the same measures as the Stage 3 OLAP queries: requests, closed, resolution % and average resolution days (closed requests). "
           "They apply to the days selected above.")
    dims = D.OLAP_DIMENSIONS
    low_card = {k: v for k, v in dims.items() if k in ("Category group", "Category", "Agency", "Borough", "Weekday", "Day type", "Week of year")}
    op = st.radio("Operation", ["Slice", "Dice", "Roll-up", "Drill-down", "Pivot"], horizontal=True, key="olap_op")

    def members(col: str) -> list:
        return sorted(df[col].dropna().unique().tolist(), key=lambda v: str(v))

    if op == "Slice":
        a, b, c = st.columns(3)
        sdim = a.selectbox("Slice on", list(dims), index=list(dims).index("Borough"), key="sl_dim")
        smem = b.selectbox("Member", members(dims[sdim]), key="sl_mem")
        by = c.selectbox("Show by", [k for k in dims if k != sdim], index=0, key="sl_by")
        res = D.olap_aggregate(D.olap_filter(df, {dims[sdim]: [smem]}), [dims[by]])
        st.caption(f"{len(res)} rows; requests where {sdim} = {smem}")
        U.table(prettify(res).head(60))
        if len(res):
            top = res.head(15).copy()
            top[dims[by]] = top[dims[by]].astype(str)
            U.plot(C.hbar(top, dims[by], "requests", x_title="Requests", height=max(260, 30 * len(top) + 60)), "olap_slice")
    elif op == "Dice":
        a, b, c = st.columns(3)
        cats = a.multiselect("Category", members("Category_Name"), default=[], key="di_cat")
        bors = b.multiselect("Borough", members("Borough_Name"), default=[], key="di_bor")
        deps = c.multiselect("Agency", members("Department_Code"), default=[], key="di_dep")
        d, e = st.columns(2)
        daytype = d.multiselect("Day type", ["Weekday", "Weekend"], default=[], key="di_wk")
        grp = e.multiselect("Group by", list(low_card), default=["Category", "Borough"], max_selections=2, key="di_grp")
        sub = D.olap_filter(df, {"Category_Name": cats, "Borough_Name": bors, "Department_Code": deps, "Weekend": daytype})
        res = D.olap_aggregate(sub, [dims[g] for g in grp]) if grp else D.olap_aggregate(sub, [])
        st.caption(f"{len(sub):,} requests match; empty selections mean 'all'.")
        U.table(prettify(res).head(80))
    elif op == "Roll-up":
        a, b = st.columns(2)
        hier = a.selectbox("Hierarchy", list(D.OLAP_HIERARCHIES), key="ru_h")
        levels = D.OLAP_HIERARCHIES[hier]
        names = {v: k for k, v in dims.items()}
        lvl = b.selectbox("Roll up to level", levels, format_func=lambda c: names.get(c, c), key="ru_l")
        res = D.olap_rollup(df, hier, lvl)
        U.table(prettify(res).head(80))
        st.caption("The last row ('ALL') is the grand total.")
    elif op == "Drill-down":
        hier = st.selectbox("Hierarchy", list(D.OLAP_HIERARCHIES), key="dr_h")
        levels = D.OLAP_HIERARCHIES[hier]
        names = {v: k for k, v in dims.items()}
        chosen: list = []
        for i in range(len(levels)):
            lvl, tbl = D.olap_drill(df, hier, chosen)
            st.markdown(f"**Level {i + 1}: {names.get(lvl, lvl)}**" + (f" within {', '.join(str(c) for c in chosen)}" if chosen else ""))
            U.table(prettify(tbl).head(40))
            if i == len(levels) - 1 or tbl.empty:
                break
            pick = st.selectbox(f"Drill into a {names.get(lvl, lvl).lower()}", ["(stay at this level)"] + tbl[lvl].tolist(), key=f"dr_{hier}_{i}")
            if pick == "(stay at this level)":
                break
            chosen.append(pick)
    else:
        a, b, c = st.columns(3)
        names = list(low_card)
        rdim = a.selectbox("Rows", names, index=names.index("Category"), key="pv_r")
        cdim = b.selectbox("Columns", [n for n in names if n != rdim], index=[n for n in names if n != rdim].index("Borough") if "Borough" in names and rdim != "Borough" else 0, key="pv_c")
        measure = c.selectbox("Measure", list(PRETTY), format_func=lambda m: PRETTY[m], key="pv_m")
        pv = D.olap_pivot(df, low_card[rdim], low_card[cdim], measure)
        st.dataframe(pv.reset_index(), width="stretch", hide_index=True)
        core = pv.drop(index="Total", columns="Total", errors="ignore")
        U.plot(C.matrix_heatmap(core, height=max(260, 34 * len(core) + 80), title=PRETTY[measure]), "olap_pivot")
    U.source("olap")
