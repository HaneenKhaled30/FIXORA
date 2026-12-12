"""FIXORA dashboard entry point.

Run from the project root:   streamlit run dashboard/app.py
"""
from pathlib import Path

import streamlit as st
from PIL import Image

HERE = Path(__file__).resolve().parent

with Image.open(HERE / "assets" / "favicon_64.png") as _icon:
    _page_icon = _icon.copy()
st.set_page_config(page_title="FIXORA", page_icon=_page_icon, layout="wide", initial_sidebar_state="expanded")

import fixora_data as D          # noqa: E402  (after set_page_config, which must be the first Streamlit call)
import fixora_html as H          # noqa: E402
import fixora_ui as U            # noqa: E402

st.markdown(f"<style>{H.css()}</style>", unsafe_allow_html=True)

PAGES = [  # key, file, title, icon
    ("home", "home.py", "Home", ":material/home:"),
    ("overview", "overview.py", "Overview", ":material/dashboard:"),
    ("analysis", "analysis.py", "Analysis", ":material/analytics:"),
    ("maps", "maps.py", "Maps", ":material/map:"),
    ("data-mining", "data_mining.py", "Data Mining", ":material/model_training:"),
    ("insights", "insights.py", "Insights", ":material/lightbulb:"),
    ("about", "about.py", "About", ":material/info:"),
]
pages = {key: st.Page(f"views/{file}", title=title, url_path=key, default=(key == "home"))
         for key, file, title, icon in PAGES}
st.session_state["pages"] = pages   # page objects, used for the links inside pages
current = st.navigation(list(pages.values()), position="hidden")

with st.sidebar:
    U.show(H.sidebar_logo())
    for page in pages.values():
        st.page_link(page, label=page.title, width="stretch")
    U.show(H.sidebar_footer())

U.show(H.topbar(D.period()["label"]))
current.run()
