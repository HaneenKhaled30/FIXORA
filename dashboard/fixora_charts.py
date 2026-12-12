"""FIXORA Plotly figures. Every function takes plain DataFrames from `fixora_data` and returns a figure.

Written for Plotly 7 (MapLibre based `Densitymap` / `Scattermap`; the removed Mapbox traces are not used).
Colours come from the FIXORA identity (`fixora_html`). Category colours are fixed so a category looks the
same in every chart. Tooltips always show the full category name (decision D25).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

import fixora_html as H

FONT = dict(family="Inter, 'Segoe UI', Arial, sans-serif", color=H.INK, size=12)
GRID = "rgba(12,32,56,.10)"
SEQ = ["#0C2038", "#2F6FB0", "#6EB1F0", "#DCB884", "#C9772B", "#7F8FA6"]
HEAT = [[0.0, "#F4EFE4"], [0.5, "#E3C08C"], [1.0, "#0C2038"]]
MAP_HEAT = [[0.0, "rgba(255,237,160,0)"], [0.25, "rgba(254,217,118,.75)"], [0.55, "rgba(253,141,60,.85)"],
            [0.8, "rgba(227,26,28,.9)"], [1.0, "rgba(128,0,38,.95)"]]


def style(fig: go.Figure, height: int = 340, legend: bool = False, margin: dict | None = None) -> go.Figure:
    fig.update_layout(
        height=height, font=FONT, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin=margin or dict(l=10, r=10, t=30, b=10), showlegend=legend, colorway=SEQ,
        hoverlabel=dict(bgcolor=H.NAVY_1, font=dict(color="#FFFFFF", family=FONT["family"])),
    )
    fig.update_xaxes(gridcolor=GRID, zerolinecolor=GRID, linecolor=GRID)
    fig.update_yaxes(gridcolor=GRID, zerolinecolor=GRID, linecolor=GRID)
    return fig


def _cat_color(full_name: str) -> str:
    return H.CATEGORY_COLORS.get(full_name, H.NAVY_2)


# ------------------------------------------------------------------------------------------ Overview / Home
def category_donut(dist: pd.DataFrame, height: int = 300) -> go.Figure:
    """dist: output of `distribution('Category_Name')`."""
    fig = go.Figure(go.Pie(
        labels=dist["Category_Short"], values=dist["requests"], hole=0.62, sort=False, direction="clockwise",
        marker=dict(colors=[_cat_color(c) for c in dist["Category_Name"]], line=dict(color="#FFFFFF", width=2)),
        customdata=dist["Category_Name"], textinfo="none",
        hovertemplate="<b>%{customdata}</b><br>%{value:,} requests (%{percent})<extra></extra>"))
    total = int(dist["requests"].sum())
    fig.add_annotation(text=f"<b>{total:,}</b><br>Total", x=0.5, y=0.5, showarrow=False, font=dict(size=18, color=H.NAVY_1))
    return style(fig, height, margin=dict(l=0, r=0, t=0, b=0))


def hbar(df: pd.DataFrame, label: str, value: str, *, full_label: str | None = None, color_by_category: bool = False,
         text_fmt: str = "{:,.0f}", height: int | None = None, x_title: str = "", color: str = H.NAVY_1,
         suffix: str = "") -> go.Figure:
    """Horizontal bars, largest on top. `label` is the shown (short) name, `full_label` the tooltip name."""
    d = df.iloc[::-1]
    full = d[full_label] if full_label else d[label]
    colors = [_cat_color(n) for n in full] if color_by_category else color
    fig = go.Figure(go.Bar(
        y=d[label], x=d[value], orientation="h", marker=dict(color=colors), customdata=full,
        text=[text_fmt.format(v) + suffix for v in d[value]], textposition="outside", cliponaxis=False,
        hovertemplate="<b>%{customdata}</b><br>" + (x_title or value) + ": %{x:,.2f}" + suffix + "<extra></extra>"))
    fig.update_xaxes(title=x_title, rangemode="tozero")
    fig.update_yaxes(automargin=True)
    return style(fig, height or max(240, 46 * len(d) + 60), margin=dict(l=10, r=40, t=10, b=30))


def vbar(df: pd.DataFrame, x: str, y: str, *, color: str = H.NAVY_1, text_fmt: str = "{:,.0f}", height: int = 320,
         y_title: str = "", x_title: str = "", highlight_max: bool = False, suffix: str = "") -> go.Figure:
    colors = [color] * len(df)
    if highlight_max and len(df):
        colors[int(np.argmax(df[y].to_numpy()))] = H.GOLD_DARK
    fig = go.Figure(go.Bar(
        x=df[x], y=df[y], marker=dict(color=colors), text=[text_fmt.format(v) + suffix for v in df[y]],
        textposition="outside", cliponaxis=False,
        hovertemplate="%{x}<br>" + (y_title or y) + ": %{y:,.2f}" + suffix + "<extra></extra>"))
    fig.update_yaxes(title=y_title, rangemode="tozero")
    fig.update_xaxes(title=x_title, type="category")
    return style(fig, height, margin=dict(l=10, r=10, t=20, b=10))


def line(df: pd.DataFrame, x: str, y: str, *, color: str = H.NAVY_1, height: int = 300, y_title: str = "") -> go.Figure:
    fig = go.Figure(go.Scatter(x=df[x], y=df[y], mode="lines+markers", line=dict(color=color, width=2.4),
                               marker=dict(size=6, color=color),
                               hovertemplate="%{x}<br>" + (y_title or y) + ": %{y:,.0f}<extra></extra>"))
    fig.update_yaxes(title=y_title, rangemode="tozero")
    return style(fig, height, margin=dict(l=10, r=10, t=20, b=10))


def grouped_bars(df: pd.DataFrame, x: str, series: list[tuple[str, str, str]], height: int = 320, suffix: str = "") -> go.Figure:
    """series: (column, legend name, colour)."""
    fig = go.Figure()
    for col, name, colr in series:
        fig.add_trace(go.Bar(x=df[x], y=df[col], name=name, marker=dict(color=colr),
                             hovertemplate=name + ": %{y:,.2f}" + suffix + "<extra>%{x}</extra>"))
    fig.update_layout(barmode="group")
    fig.update_yaxes(rangemode="tozero")
    return style(fig, height, legend=True, margin=dict(l=10, r=10, t=20, b=10))


# ------------------------------------------------------------------------------------------ Analysis
def duration_histogram(hours: pd.Series, height: int = 320) -> go.Figure:
    """Histogram of resolution time on a log scale (hours + 1), closed requests only."""
    logv = np.log10(hours.to_numpy(dtype=float) + 1.0)
    fig = go.Figure(go.Histogram(x=logv, nbinsx=60, marker=dict(color=H.NAVY_1),
                                 hovertemplate="log10(hours + 1) = %{x:.2f}<br>%{y:,} requests<extra></extra>"))
    ticks = [0, 1, 2, 3, 4]
    fig.update_xaxes(tickvals=ticks, ticktext=["0 h", "9 h", "99 h (4 d)", "999 h (42 d)", "9,999 h"], title="Resolution time (log scale)")
    fig.update_yaxes(title="Requests")
    for hrs, lab in ((24, "1 day"), (168, "7 days")):
        fig.add_vline(x=np.log10(hrs + 1), line=dict(color=H.GOLD_DARK, dash="dash", width=1.5),
                      annotation_text=lab, annotation_position="top")
    return style(fig, height, margin=dict(l=10, r=10, t=30, b=10))


def matrix_heatmap(m: pd.DataFrame, suffix: str = "", height: int = 330, title: str = "") -> go.Figure:
    z = m.to_numpy(dtype=float)
    fig = go.Figure(go.Heatmap(
        z=z, x=list(m.columns), y=list(m.index), colorscale=HEAT, xgap=2, ygap=2,
        text=[[f"{v:.1f}{suffix}" if pd.notna(v) else "" for v in row] for row in z], texttemplate="%{text}",
        hovertemplate="%{y}<br>%{x}: %{z:.1f}" + suffix + "<extra></extra>", colorbar=dict(title=title, thickness=12)))
    fig.update_yaxes(autorange="reversed", automargin=True)
    return style(fig, height, margin=dict(l=10, r=10, t=10, b=10))


# ------------------------------------------------------------------------------------------ Maps
def density_grid(points: pd.DataFrame, step: float = 0.002) -> pd.DataFrame:
    """Aggregate points to a small grid (about 200 m) with a weight; used for the small Home map only."""
    g = points.assign(lat=(points["Latitude"] / step).round() * step, lon=(points["Longitude"] / step).round() * step)
    return g.groupby(["lat", "lon"]).size().rename("w").reset_index()


def city_map(points: pd.DataFrame, hotspot_df: pd.DataFrame | None, *, map_style: str, height: int = 560,
             weighted: bool = False, radius: int = 9, show_hotspots: bool = True,
             selected: pd.Series | None = None) -> go.Figure:
    """Density layer (all located requests) plus hotspot markers (saved DBSCAN clusters)."""
    fig = go.Figure()
    if len(points):
        if weighted:
            g = density_grid(points)
            lat, lon, z = g["lat"], g["lon"], g["w"]
        else:
            lat, lon, z = points["Latitude"], points["Longitude"], np.ones(len(points))
        fig.add_trace(go.Densitymap(lat=lat, lon=lon, z=z, radius=radius, colorscale=MAP_HEAT, showscale=False,
                                    opacity=0.9, name="Request density", hoverinfo="skip"))
        center = dict(lat=float(np.mean(lat)), lon=float(np.mean(lon)))
    elif hotspot_df is not None and len(hotspot_df):
        center = dict(lat=float(hotspot_df["lat"].mean()), lon=float(hotspot_df["lon"].mean()))
    else:
        center = dict(lat=40.71, lon=-73.96)
    if show_hotspots and hotspot_df is not None and len(hotspot_df):
        size = 9 + 20 * np.sqrt(hotspot_df["requests"] / hotspot_df["requests"].max())
        hover = [f"<b>Hotspot {int(r.Cluster)}</b><br>{r.main_category}<br>{int(r.requests):,} requests<br>"
                 f"Recurrence {r.pct_recurring:.1f}%<br>{r.borough}" for r in hotspot_df.itertuples()]
        fig.add_trace(go.Scattermap(lat=hotspot_df["lat"], lon=hotspot_df["lon"], mode="markers", name="DBSCAN hotspots",
                                    marker=dict(size=size, color=H.GOLD, opacity=0.95), text=hover,
                                    hovertemplate="%{text}<extra></extra>"))
    if selected is not None:   # ring around the hotspot chosen in the details panel
        fig.add_trace(go.Scattermap(lat=[selected["lat"]], lon=[selected["lon"]], mode="markers", name="Selected hotspot",
                                    marker=dict(size=44, color=H.NAVY_1, opacity=0.35), hoverinfo="skip"))
    fig.update_layout(map=dict(style=map_style, center=center, zoom=9.6), legend=dict(
        orientation="h", yanchor="bottom", y=0.01, xanchor="left", x=0.01, bgcolor="rgba(255,255,255,.85)"))
    return style(fig, height, legend=show_hotspots, margin=dict(l=0, r=0, t=0, b=0))


# ------------------------------------------------------------------------------------------ Data mining
def model_bars(mc: pd.DataFrame, height: int = 340) -> go.Figure:
    fig = go.Figure()
    for col, name, colr in (("Test ROC-AUC", "Test ROC-AUC", H.NAVY_1), ("Test PR-AUC", "Test PR-AUC", H.GOLD)):
        fig.add_trace(go.Bar(x=mc["Model"], y=mc[col], name=name, marker=dict(color=colr),
                             text=[f"{v:.3f}" for v in mc[col]], textposition="outside", cliponaxis=False,
                             hovertemplate=name + ": %{y:.4f}<extra>%{x}</extra>"))
    fig.update_layout(barmode="group")
    fig.update_yaxes(range=[0, 1.05])
    return style(fig, height, legend=True, margin=dict(l=10, r=10, t=20, b=10))


def importance_bars(fi: pd.DataFrame, height: int = 400) -> go.Figure:
    d = fi.sort_values("auc_drop")
    fig = go.Figure(go.Bar(y=d["feature"], x=d["auc_drop"], orientation="h", marker=dict(color=H.NAVY_1),
                           text=[f"{v:.4f}" for v in d["auc_drop"]], textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}<br>Drop in test ROC-AUC: %{x:.4f}<extra></extra>"))
    fig.update_xaxes(title="Drop in test ROC-AUC when the feature is shuffled")
    return style(fig, height, margin=dict(l=10, r=50, t=10, b=30))


def risk_bars(seg: pd.DataFrame, top: int = 15, height: int = 460) -> go.Figure:
    d = seg.sort_values("pct_delayed", ascending=False).head(top).iloc[::-1]
    labels = [f"{r.Category_Name} - {r.Borough_Name}" for r in d.itertuples()]
    fig = go.Figure(go.Bar(y=labels, x=d["pct_delayed"], orientation="h",
                           marker=dict(color=[_cat_color(c) for c in d["Category_Name"]]), customdata=d["closed_n"],
                           text=[f"{v:.1f}%" for v in d["pct_delayed"]], textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}<br>Delayed over 7 days: %{x:.1f}%<br>Closed requests: %{customdata:,}<extra></extra>"))
    fig.update_xaxes(title="Closed requests delayed over 7 days (%)", range=[0, 100])
    fig.update_yaxes(automargin=True)
    return style(fig, height, margin=dict(l=10, r=40, t=10, b=30))


def hotspot_bars(h: pd.DataFrame, top: int = 15, height: int = 440) -> go.Figure:
    d = h.head(top).iloc[::-1]
    labels = [f"#{int(r.Cluster)} {r.borough} - {r.category_short}" for r in d.itertuples()]
    fig = go.Figure(go.Bar(y=labels, x=d["requests"], orientation="h",
                           marker=dict(color=[_cat_color(c) for c in d["main_category"]]), customdata=d["main_category"],
                           text=[f"{int(v):,}" for v in d["requests"]], textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}<br>%{customdata}<br>%{x:,} requests<extra></extra>"))
    fig.update_xaxes(title="Requests in the hotspot")
    fig.update_yaxes(automargin=True)
    return style(fig, height, margin=dict(l=10, r=50, t=10, b=30))


def rules_scatter(r: pd.DataFrame, height: int = 420) -> go.Figure:
    fig = go.Figure(go.Scatter(
        x=r["support"], y=r["confidence"], mode="markers",
        marker=dict(size=10 + 5 * r["lift"].clip(upper=6), color=r["lift"], colorscale=HEAT, showscale=True,
                    colorbar=dict(title="Lift", thickness=12), line=dict(color="#FFFFFF", width=1)),
        text=[f"{a} -> {c}" for a, c in zip(r["antecedent"], r["consequent"])],
        hovertemplate="%{text}<br>Support %{x:.4f}<br>Confidence %{y:.3f}<extra></extra>"))
    fig.update_xaxes(title="Support (share of all requests)")
    fig.update_yaxes(title="Confidence")
    return style(fig, height, margin=dict(l=10, r=10, t=10, b=30))
