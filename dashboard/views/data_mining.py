"""Data Mining: saved Stage 5 results only (no re-training, no new scoring)."""
import streamlit as st

import fixora_charts as C
import fixora_data as D
import fixora_html as H
import fixora_ui as U

U.show(H.section("Data Mining"))

tabs = st.tabs(["Model Comparison", "Feature Importance", "Risk Segments", "Hotspots", "Association Rules"])

with tabs[0]:
    mc = D.model_comparison()
    U.note("<b>Task:</b> predict which closed requests take more than 7 days (target Delayed_7d; 34,366 closed requests, 14.8% delayed) "
           "using only information known when the request is created. The 7-day threshold is a team-defined choice.")
    with U.card():
        U.show(H.card_title("Test ROC-AUC and PR-AUC by model", "bars"))
        U.plot(C.model_bars(mc), "dm_models")
    U.table(mc)
    st.caption("The baseline always predicts 'not delayed': its PR-AUC equals the delayed share, which is the reference for the other models.")
    U.show(H.section("Robustness", "Reference model with fewer features"))
    U.table(D.model_robustness())
    U.source("dm_models")
    U.saved_figure(5, "01_classification_evaluation.png", "Saved Stage 5 figure: classification evaluation")

with tabs[1]:
    with U.card():
        U.show(H.card_title("Permutation importance", "bars"))
        U.plot(C.importance_bars(D.feature_importance()), "dm_importance")
    U.table(D.feature_importance().rename(columns={"feature": "Feature", "auc_drop": "Drop in test ROC-AUC"}))
    U.note("Importance shows what the model relies on, not why requests are slow. With one month of data, features such as day of month "
           "and borough cannot be separated from chance.")
    U.source("dm_importance")
    U.saved_figure(5, "02_classification_feature_importance.png", "Saved Stage 5 figure: feature importance")

with tabs[2]:
    seg = D.risk_segments()
    top = st.slider("Segments shown in the chart", 5, len(seg), min(15, len(seg)), key="dm_top_risk")
    with U.card():
        U.show(H.card_title("Share of closed requests delayed over 7 days, by category and borough"))
        U.plot(C.risk_bars(seg, top=top), "dm_risk")
    U.table(seg.rename(columns={"Category_Name": "Category", "Borough_Name": "Borough", "closed_n": "Closed requests", "pct_delayed": "Delayed over 7 days %"}))
    U.source("dm_risk")

with tabs[3]:
    h = D.hotspots()
    U.show(H.stat_cards([
        dict(k="Hotspots", v=f"{len(h)}", l="DBSCAN clusters (150 m, at least 25 requests)"),
        dict(k="Requests inside", v=f"{int(h['requests'].sum()):,}", l="Requests in hotspots", d="The rest of the located requests are isolated (noise)"),
        dict(k="Largest", v=f"{int(h['requests'].max()):,}", l="Requests in the largest hotspot"),
    ]))
    with U.card():
        U.show(H.card_title("Largest hotspots", "pin"))
        U.plot(C.hotspot_bars(h), "dm_hotspots")
    U.table(h[["Cluster", "borough", "category_short", "main_category", "main_complaint", "requests", "pct_recurring", "median_days", "main_category_share_pct"]].rename(columns={
        "borough": "Borough", "category_short": "Category", "main_category": "Primary Issue Category (full name)", "main_complaint": "Main complaint",
        "requests": "Number of Requests", "pct_recurring": "Recurrence %", "median_days": "Median days", "main_category_share_pct": "Main category share %"}))
    st.page_link(st.session_state["pages"]["maps"], label="Open the interactive map", icon=":material/map:")
    U.source("map_hotspots")

with tabs[4]:
    show_all = st.toggle("Show all saved target rules (185) instead of the strong rules (22)", value=False, key="dm_rules_all")
    rules = D.association_rules(strong=not show_all)
    U.note("Apriori, minimum support 1%, itemsets of up to 3 items. Support is measured over all 35,164 requests. "
           "Lift above 1 means the combination is followed by the outcome (delay, recurrence or still open) more often than average. "
           "Base rates in the rules: delayed 14.5% of all requests, recurring 23.0%.")
    with U.card():
        U.show(H.card_title("Support, confidence and lift", "bars"))
        U.plot(C.rules_scatter(rules), "dm_rules")
    U.table(rules.rename(columns={"antecedent": "If", "consequent": "Then", "support": "Support", "confidence": "Confidence", "lift": "Lift", "n_requests": "Requests"}))
    U.source("dm_rules")
    U.saved_figure(5, "05_association_rules.png", "Saved Stage 5 figure: association rules")
