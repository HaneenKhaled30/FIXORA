"""About: logo, Project Objectives, Data Limitations & Methodology, and a wide city footer."""
import streamlit as st

import fixora_about as A
import fixora_data as D
import fixora_html as H
import fixora_ui as U

cov = D.location_coverage()

U.show(A.style_block())

_, centre, _ = st.columns([1, 2.4, 1])
with centre:
    U.show(H.about_logo())

# --- Project Objectives -------------------------------------------------------------------------
U.show(A.heading("What the project sets out to do", "Project Objectives"))
U.show(A.objectives([
    dict(icon="analyze", title="Analyze urban service requests",
         text="Indicators K1-K10 and the distribution of requests by category, borough and agency.", pages=["Overview", "Analysis"]),
    dict(icon="recurring", title="Identify recurring issue patterns",
         text="Recurrence by category and borough, and the association rules that end in recurrence.", pages=["Analysis", "Data Mining"]),
    dict(icon="hotspot", title="Explore geographic hotspots",
         text="A density map of requests and the DBSCAN hotspots saved in Stage 5.", pages=["Maps", "Data Mining"]),
    dict(icon="performance", title="Evaluate service resolution performance",
         text="Resolution rates and times, delays over seven days, and the four agencies compared.", pages=["Overview", "Analysis"]),
    dict(icon="decision", title="Support data-driven decision-making",
         text="Findings and recommendations that stay within what the data supports.", pages=["Insights"]),
]))

# --- Data Limitations & Methodology --------------------------------------------------------------
limits_html = A.limitations([
    dict(icon="scope", tag="Scope", title="One month, one city", text="Data covers one month and one city only."),
    dict(icon="status", tag="Status", title="Closed is not fixed",
         text="Closed status does not necessarily confirm that the reported issue was physically fixed."),
    dict(icon="export", tag="Provenance", title="Export date unknown", text="The original data export date is not documented."),
    dict(icon="coords", tag="Location", title="Coordinates missing",
         text=f"{cov['missing_pct']}% of requests have missing geographic coordinates."),
    dict(icon="threshold", tag="Definition", title="Delay threshold",
         text="The seven-day delay threshold is a team-defined analytical choice, not an official government target."),
]).replace("{HEAD}", A.heading("Read the numbers with care", "Data Limitations & Methodology"))
U.show(limits_html)

# --- footer ---------------------------------------------------------------------------------------
U.show(A.city_footer("Better Understanding.<br><span>Smarter Urban Decisions.</span>"))
