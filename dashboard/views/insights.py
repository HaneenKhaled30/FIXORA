"""Insights: summary of the Stage 7 findings, recommendations and limits. Content comes from docs/stage7_insights.json."""
import json

import streamlit as st

import fixora_data as D
import fixora_html as H
import fixora_ui as U

U.show(H.section("Insights"))
path = D.ROOT / "docs" / "stage7_insights.json"
if not path.exists():
    st.info("The Stage 7 insights are added here when the Stage 7 report is finished (docs/stage7_insights.json).")
else:
    content = json.loads(path.read_text(encoding="utf-8"))
    tags = sorted({i.get("tag", "Interpretation") for i in content["insights"]})
    shown = st.multiselect("Evidence level", tags, default=tags, key="ins_tags")
    groups = content.get("groups") or [{"name": "Insights", "ids": [i["id"] for i in content["insights"]]}]
    by_id = {i["id"]: i for i in content["insights"]}
    for g in groups:
        items = [by_id[x] for x in g["ids"] if x in by_id and by_id[x].get("tag", "Interpretation") in shown]
        if not items:
            continue
        U.show(H.section(g["name"]))
        for i in items:
            with U.card():
                U.show(H.insight_card(i))
    recs = content.get("recommendations", [])
    if recs:
        U.show(H.section("Strategic recommendations", "Proposals for review, ordered by the size of the evidence (not by cost or feasibility, which the data do not contain)"))
        import pandas as pd
        U.table(pd.DataFrame(recs).rename(columns={"id": "#", "text": "Recommendation", "based": "Based on", "level": "Evidence",
                                                    "size": "Size of the evidence", "need": "Needed before acting"}))
    U.note("[Verified] = a number read directly from the saved project files. [Interpretation] = our reading of those numbers; "
           "it is not proven by the data.", "info")
