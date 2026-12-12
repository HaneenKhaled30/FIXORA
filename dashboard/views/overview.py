"""Overview: indicators K1-K10, distributions and the comparison of the four agencies."""
import pandas as pd
import streamlit as st

import fixora_charts as C
import fixora_data as D
import fixora_html as H
import fixora_ui as U

p = D.period()
U.show(H.section("Overview"))
d1, d2 = U.day_filter("overview")
full_month = (d1, d2) == (p["min_day"], p["max_day"])
k = D.kpis(d1, d2)
dr = D.delay_rates(d1, d2)
st.caption(f"Showing requests created: {U.day_caption(d1, d2)}")

unspec = f"Includes {k['unspecified']} Unspecified" if k["unspecified"] else "Closed status not yet recorded"
basis = " (Association Rules support basis)" if full_month else ""
U.show(H.stat_cards([
    dict(k="K1", v=f"{k['k1']:,}", l="Total reported issues", d="Requests in the selected days"),
    dict(k="K2", v=f"{k['k2']:,}", l="Open (K2)", d="Status marked open"),
    dict(k="Not closed", v=f"{k['not_closed']:,}", l="Not closed", d=unspec),
    dict(k="K3", v=f"{k['k3']:,}", l="Resolved (closed) issues", d="Closed with a resolution time"),
    dict(k="K4", v=f"{k['k4']:.2f}%", l="Issue resolution rate", d="K3 / K1"),
    dict(k="K5", v=f"{k['k5']:.2f} days", l="Average resolution time", d=f"Median: {k['median_days']:.1f} days"),
    dict(k="K8", v=f"{k['k8_pct']:.2f}%", l="Recurring issue rate", d=f"{int(k['k8']['issues_with_known_location']):,} requests with known location"),
    dict(k="K9", v=f"{k['k9_pct']:.2f}%", l="Resolved within 7 days", d="Of closed requests with a duration"),
    dict(k="Delay", v=f"{dr['pct_among_closed']:.1f}%", l="Delayed over 7 days among closed requests",
         d=f"{dr['delayed_n']:,} / {dr['closed_n']:,}"),
    dict(k="Delay", v=f"{dr['pct_among_all']:.1f}%", l="Delayed over 7 days among all requests",
         d=f"{dr['delayed_n']:,} / {dr['all_n']:,}{basis}"),
]))
U.note("Two delay shares are shown because they use different denominators: closed requests only, or all requests "
       "(the basis used for association-rule support in Stage 5). Neither is an error. The 7-day threshold is a "
       "team-defined analytical choice, not an official target.")
U.source("kpis")

col1, col2 = st.columns(2)
with col1:
    with U.card():
        U.show(H.card_title("Requests by category"))
        cat = D.distribution("Category_Name", d1, d2)
        U.plot(C.hbar(cat, "Category_Short", "requests", full_label="Category_Name", color_by_category=True,
                      x_title="Requests", height=330), "ov_cat")
        U.source("category_distribution")
with col2:
    with U.card():
        U.show(H.card_title("Requests by borough (K7)", "pin"))
        k7 = k["k7"].rename(columns={"borough_name": "Borough", "issues": "Requests", "share_pct": "Share %"})
        U.plot(C.hbar(k7, "Borough", "Requests", x_title="Requests", height=330), "ov_boro")
        U.source("borough_distribution")

row1, row2 = st.columns(2)
with row1:
    with U.card():
        U.show(H.card_title("Average resolution time by category (K6)", "bars"))
        k6 = k["k6"].copy()
        k6["Category_Short"] = k6["category_name"].map(D.CATEGORY_SHORT)
        U.plot(C.hbar(k6, "Category_Short", "avg_resolution_days", full_label="category_name", color_by_category=True,
                      text_fmt="{:,.2f}", x_title="Average resolution time (days, closed requests)", height=330), "ov_k6")
        U.source("kpis")
with row2:
    with U.card():
        U.show(H.card_title("Requests by agency"))
        by_agency = k["k10"][["department_code", "issues"]].sort_values("issues", ascending=False).rename(columns={"department_code": "Agency", "issues": "Requests"})
        U.plot(C.hbar(by_agency, "Agency", "Requests", x_title="Requests", height=330), "ov_agency_count")
        U.source("agency_comparison")

U.show(H.section("Agency comparison (K10)", "DEP, DOT, DPR and DSNY on resolution rate, average resolution time and closure within 7 days"))
k10 = k["k10"].copy()
names = D.department_names()
k10["Agency"] = k10["department_code"].map(lambda c: f"{c}")
c1, c2, c3 = st.columns(3)
with c1:
    with U.card():
        U.show(H.card_title("Resolution rate (%)"))
        U.plot(C.vbar(k10, "Agency", "resolution_rate_pct", text_fmt="{:.2f}", suffix="%", height=280, y_title="Resolution rate (%)"), "ov_ag1")
with c2:
    with U.card():
        U.show(H.card_title("Average resolution time (days)"))
        U.plot(C.vbar(k10, "Agency", "avg_resolution_days", text_fmt="{:.2f}", color=H.GOLD_DARK, height=280, y_title="Days"), "ov_ag2")
with c3:
    with U.card():
        U.show(H.card_title("Closed within 7 days (%)"))
        U.plot(C.vbar(k10, "Agency", "resolved_within_7_days_pct", text_fmt="{:.2f}", suffix="%", color="#2F6FB0", height=280, y_title="Closed within 7 days (%)"), "ov_ag3")
agency_table = pd.DataFrame({
    "Agency": k10["department_code"], "Full name": k10["department_code"].map(names),
    "Requests": k10["issues"], "Closed": k10["resolved_issues"], "Resolution rate %": k10["resolution_rate_pct"],
    "Average days": k10["avg_resolution_days"], "Closed within 7 days %": k10["resolved_within_7_days_pct"]})
U.table(agency_table)
U.source("agency_comparison")
