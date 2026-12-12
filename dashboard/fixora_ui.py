"""Streamlit helpers shared by the FIXORA pages (layout, filters, charts, tables, basemap choice)."""
from __future__ import annotations

import socket

import pandas as pd
import streamlit as st

import fixora_data as D
import fixora_html as H
from sources import source_text

PLOT_CONFIG = {"displaylogo": False, "responsive": True, "modeBarButtonsToRemove": ["select2d", "lasso2d"]}


def show(html: str) -> None:
    st.markdown(html, unsafe_allow_html=True)


def source(source_id: str) -> None:
    """Source files are kept in sources.py (and in the reports) but are no longer printed on the pages."""
    return None


def note(text: str, kind: str = "info") -> None:
    show(H.note(text, kind))


def plot(fig, key: str) -> None:
    st.plotly_chart(fig, width="stretch", theme=None, config=PLOT_CONFIG, key=key)


def table(df: pd.DataFrame, **column_config) -> None:
    st.dataframe(df, width="stretch", hide_index=True, column_config=column_config or None)


def card():
    return st.container(border=True)


def day_filter(page_key: str) -> tuple[int, int]:
    """Day range inside the reporting month. The choice is remembered when moving between pages (decision D10)."""
    p = D.period()
    lo, hi = p["min_day"], p["max_day"]
    cur = st.session_state.get("fx_days", (lo, hi))
    d1, d2 = st.slider(f"Days in {p['label']}", lo, hi, cur, key=f"days_{page_key}",
                       help="Filters requests by the day they were created. Applies to the charts and tables on this page.")
    st.session_state["fx_days"] = (d1, d2)
    return int(d1), int(d2)


def day_caption(d1: int, d2: int) -> str:
    p = D.period()
    if (d1, d2) == (p["min_day"], p["max_day"]):
        return f"Whole month: {p['label']}"
    return f"{d1}-{d2} {p['label']}"


@st.cache_data(ttl=120, show_spinner=False)
def _tiles_reachable() -> bool:
    try:
        socket.create_connection(("tile.openstreetmap.org", 443), timeout=1.5).close()
        return True
    except OSError:
        return False


def basemap_style(choice: str = "Auto") -> tuple[str, str]:
    """Returns (plotly map style, message). Online tiles when reachable, plain background otherwise (decision D9).
    The check runs on the computer that runs the app; the browser loads the tiles."""
    if choice == "Offline":
        return "white-bg", "Offline basemap (plain background)."
    if choice == "Online":
        return "open-street-map", "Online basemap (OpenStreetMap tiles; needs internet in the browser)."
    if _tiles_reachable():
        return "open-street-map", "Online basemap (OpenStreetMap tiles) - internet detected."
    return "white-bg", "No internet detected: plain background is used. Points and hotspots are still shown."


def saved_figure(stage: int, name: str, caption: str) -> None:
    path = D.figure_path(stage, name)
    with st.expander(f"Saved Stage {stage} figure"):
        if path.exists():
            show(H.image_inline(path, caption))
        else:
            st.write("The saved figure was not found in the project.")
