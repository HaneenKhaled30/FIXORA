"""FIXORA data layer (Stage 6).

Read-only access to what Stages 1-5 produced. Nothing here trains a model, runs DBSCAN, or writes to the project.

* Warehouse (SQLite star schema): the original K1-K10 SQL in `database/kpi_validation_queries.sql` is executed
  as written. A day filter only swaps the fact table for a view limited to the chosen report dates
  (an in-memory copy of the database is used, the file itself is opened read-only).
* Feature table (`data/mining/mining_features.csv`, saved in Stage 4): one row per request, used for the
  Stage 4 style analysis, OLAP tools and maps.
* Saved results (`reports/stage4`, `reports/stage5`, `reports/olap`): loaded as they are.

This module does not import Streamlit, so it can be tested on its own (`tests/verify_data_layer.py`).
"""
from __future__ import annotations

import re
import sqlite3
import threading
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "database" / "fixora_dw.sqlite"
KPI_SQL_PATH = ROOT / "database" / "kpi_validation_queries.sql"
FEATURES_CSV = ROOT / "data" / "mining" / "mining_features.csv"
S4 = ROOT / "reports" / "stage4"
S5 = ROOT / "reports" / "stage5"
OLAP_DIR = ROOT / "reports" / "olap"
FIG4 = ROOT / "figures" / "stage4"
FIG5 = ROOT / "figures" / "stage5"

DELAY_HOURS = 168            # 7-day threshold: a team-defined analytical choice, not an official target
MIN_DAILY_N = 30             # a daily curve is drawn only if every day has at least this many records
MIN_CURVE_DAYS = 7           # ... and at least this many days are selected

# Short category names for narrow charts and cards (decision D25). Tables and tooltips keep the full names.
CATEGORY_SHORT = {
    "Waste & Sanitation Condition": "Waste & Sanitation",
    "Water, Sewer & Drainage": "Water & Drainage",
    "Street / Road Condition": "Street / Road",
    "Traffic Signals & Street Signs": "Traffic Signals",
    "Sidewalk / Curb Condition": "Sidewalk / Curb",
    "Street Light Condition": "Street Light",
}
DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
HOUR_BAND_ORDER = ["Night_00_05", "Morning_06_11", "Afternoon_12_17", "Evening_18_23"]
BOROUGH_ORDER = ["Brooklyn", "Queens", "Manhattan", "Bronx", "Staten Island", "Unspecified"]

_LOCK = threading.RLock()


# --------------------------------------------------------------------------------------------------
# Warehouse access
# --------------------------------------------------------------------------------------------------
@lru_cache(maxsize=1)
def _connection() -> sqlite3.Connection:
    """In-memory copy of the warehouse. The database file is opened read-only and never modified."""
    src = sqlite3.connect(DB_PATH.resolve().as_uri() + "?mode=ro", uri=True)
    mem = sqlite3.connect(":memory:", check_same_thread=False)
    src.backup(mem)
    src.close()
    return mem


def query(sql: str, params: tuple = ()) -> pd.DataFrame:
    with _LOCK:
        return pd.read_sql_query(sql, _connection(), params=params)


@lru_cache(maxsize=1)
def _kpi_blocks() -> dict[str, str]:
    text = KPI_SQL_PATH.read_text(encoding="utf-8")
    blocks: dict[str, str] = {}
    for m in re.finditer(r"-- NAME:\s*(\w+)\s*\n(.*?)(?=\n-- NAME:|\Z)", text, re.S):
        body = "\n".join(l for l in m.group(2).splitlines() if not l.strip().startswith("--"))
        blocks[m.group(1)] = body.strip().rstrip(";")
    return blocks


@lru_cache(maxsize=1)
def period() -> dict:
    """First and last report date in the warehouse and the day numbers available."""
    r = query("SELECT MIN(d.Full_Date) AS first_date, MAX(d.Full_Date) AS last_date "
              "FROM Fact_Urban_Issues f JOIN Dim_Date d ON d.Date_Key = f.Report_Date_Key").iloc[0]
    first, last = pd.Timestamp(r.first_date), pd.Timestamp(r.last_date)
    if (first.year, first.month) != (last.year, last.month):
        raise RuntimeError("FIXORA data layer expects a single reporting month")
    return {"first": first, "last": last, "min_day": int(first.day), "max_day": int(last.day),
            "label": first.strftime("%B %Y"), "year": int(first.year), "month": int(first.month)}


def _fact_source(d1: int | None, d2: int | None) -> str:
    """Name of the fact relation for a day range (the real table when the whole month is selected)."""
    p = period()
    d1 = p["min_day"] if d1 is None else int(d1)
    d2 = p["max_day"] if d2 is None else int(d2)
    if not (p["min_day"] <= d1 <= d2 <= p["max_day"]):
        raise ValueError(f"day range {d1}-{d2} outside {p['min_day']}-{p['max_day']}")
    if (d1, d2) == (p["min_day"], p["max_day"]):
        return "Fact_Urban_Issues"
    name = f"fx_{d1}_{d2}"
    lo = f"{p['year']}-{p['month']:02d}-{d1:02d}"
    hi = f"{p['year']}-{p['month']:02d}-{d2:02d}"
    with _LOCK:
        _connection().execute(
            f"CREATE VIEW IF NOT EXISTS {name} AS SELECT f.* FROM Fact_Urban_Issues f "
            f"JOIN Dim_Date d ON d.Date_Key = f.Report_Date_Key WHERE d.Full_Date BETWEEN '{lo}' AND '{hi}'")
    return name


# --------------------------------------------------------------------------------------------------
# Feature table (one row per request)
# --------------------------------------------------------------------------------------------------
@lru_cache(maxsize=1)
def analysis_table() -> pd.DataFrame:
    df = pd.read_csv(FEATURES_CSV)
    weeks = query("SELECT Day_Of_Month, Week_Of_Year FROM Dim_Date WHERE Year = ? AND Month_Number = ?",
                  (period()["year"], period()["month"]))
    df = df.merge(weeks.astype({"Day_Of_Month": int, "Week_Of_Year": int}), on="Day_Of_Month", how="left")
    df["Category_Short"] = df["Category_Name"].map(CATEGORY_SHORT)
    df["Weekend"] = np.where(df["Is_Weekend"] == 1, "Weekend", "Weekday")
    p = period()
    df["Report_Date"] = pd.to_datetime({"year": p["year"], "month": p["month"], "day": df["Day_Of_Month"]})
    return df


def days_filter(df: pd.DataFrame, d1: int | None, d2: int | None) -> pd.DataFrame:
    p = period()
    d1 = p["min_day"] if d1 is None else d1
    d2 = p["max_day"] if d2 is None else d2
    return df[(df["Day_Of_Month"] >= d1) & (df["Day_Of_Month"] <= d2)]


@lru_cache(maxsize=1)
def department_names() -> dict[str, str]:
    d = query("SELECT Department_Code, Department_Name FROM Dim_Department")
    return dict(zip(d["Department_Code"], d["Department_Name"]))


def short_category(name: str) -> str:
    return CATEGORY_SHORT.get(name, name)


# --------------------------------------------------------------------------------------------------
# K1-K10 (original SQL, optional day range)
# --------------------------------------------------------------------------------------------------
def kpis(d1: int | None = None, d2: int | None = None) -> dict:
    src = _fact_source(d1, d2)
    run = lambda name: query(_kpi_blocks()[name].replace("Fact_Urban_Issues", src)).rename(columns=str.lower)
    scalar = lambda name: run(name).iloc[0, 0]

    out = {
        "k1": int(scalar("K1_total_reported_issues")),
        "k2": int(scalar("K2_open_issues")),
        "k3": int(scalar("K3_resolved_issues")),
        "k4": float(scalar("K4_issue_resolution_rate_pct")),
        "k5": float(scalar("K5_avg_resolution_time_days")),
        "k6": run("K6_avg_resolution_time_by_category"),
        "k7": run("K7_issues_per_borough"),
        "k8": run("K8_recurring_issue_rate_pct").iloc[0].to_dict(),
        "k9": run("K9_resolved_within_7_days_pct").iloc[0].to_dict(),
        "k10": run("K10_department_performance"),
    }
    out["k8_pct"] = float(out["k8"]["recurring_issue_rate_pct"])
    out["k9_pct"] = float(out["k9"]["resolved_within_7_days_pct"])
    out["not_closed"] = out["k1"] - out["k3"]
    out["unspecified"] = int(query(
        f"SELECT COUNT(*) AS n FROM {src} f JOIN Dim_Status s ON s.Status_Key = f.Status_Key "
        "WHERE s.Status_Name = 'Unspecified'").iloc[0, 0])
    sub = days_filter(analysis_table(), d1, d2)
    closed = sub[sub["Is_Closed"] == 1]
    out["median_days"] = round(float(closed["Duration_Hours"].median()) / 24.0, 2) if len(closed) else float("nan")
    return out


def delay_rates(d1: int | None = None, d2: int | None = None) -> dict:
    """The two delay shares kept side by side (decision D20): among closed requests and among all requests."""
    sub = days_filter(analysis_table(), d1, d2)
    closed = sub[sub["Is_Closed"] == 1]
    delayed = int((closed["Duration_Hours"] > DELAY_HOURS).sum())
    return {"closed_n": int(len(closed)), "delayed_n": delayed, "all_n": int(len(sub)),
            "pct_among_closed": round(100 * delayed / len(closed), 2) if len(closed) else float("nan"),
            "pct_among_all": round(100 * delayed / len(sub), 2) if len(sub) else float("nan")}


# --------------------------------------------------------------------------------------------------
# Daily curves for the KPI tiles (decision D7)
# --------------------------------------------------------------------------------------------------
def daily_curve(kpi: str, d1: int | None = None, d2: int | None = None) -> pd.DataFrame | None:
    """Daily value of a KPI by request creation date, or None when the data cannot support a curve."""
    df = days_filter(analysis_table(), d1, d2)
    if df["Day_Of_Month"].nunique() < MIN_CURVE_DAYS:
        return None
    g = df.groupby("Day_Of_Month")
    if kpi == "k1":
        out = pd.DataFrame({"value": g.size(), "n": g.size()})
    elif kpi == "k4":
        out = pd.DataFrame({"value": 100 * g["Is_Closed"].mean(), "n": g.size()})
    elif kpi == "k5":
        c = df[df["Is_Closed"] == 1].groupby("Day_Of_Month")
        out = pd.DataFrame({"value": c["Duration_Hours"].mean() / 24.0, "n": c.size()})
    elif kpi == "k8":
        known = df[df["Is_Recurring"].notna()].groupby("Day_Of_Month")
        out = pd.DataFrame({"value": 100 * known["Is_Recurring"].mean(), "n": known.size()})
    else:
        raise ValueError(kpi)
    out = out.reset_index().rename(columns={"Day_Of_Month": "day"})
    if out["n"].min() < MIN_DAILY_N or out["value"].isna().any():
        return None
    return out


# --------------------------------------------------------------------------------------------------
# Distributions and comparisons (Overview)
# --------------------------------------------------------------------------------------------------
def distribution(by: str, d1: int | None = None, d2: int | None = None) -> pd.DataFrame:
    df = days_filter(analysis_table(), d1, d2)
    out = df.groupby(by).size().rename("requests").reset_index().sort_values("requests", ascending=False)
    out["share_pct"] = (100 * out["requests"] / out["requests"].sum()).round(1)
    if by == "Category_Name":
        out.insert(1, "Category_Short", out["Category_Name"].map(CATEGORY_SHORT))
    return out.reset_index(drop=True)


# --------------------------------------------------------------------------------------------------
# Stage 4 style analysis (Analysis page)
# --------------------------------------------------------------------------------------------------
def hourly_counts(d1=None, d2=None) -> pd.DataFrame:
    df = days_filter(analysis_table(), d1, d2)
    return df.groupby("Report_Hour").size().rename("requests").reindex(range(24), fill_value=0).reset_index()


def weekday_average(d1=None, d2=None) -> pd.DataFrame:
    """Average number of requests per calendar day, by weekday name."""
    df = days_filter(analysis_table(), d1, d2)
    daily = df.groupby(["Day_Of_Month", "Day_Name"]).size().rename("requests").reset_index()
    out = daily.groupby("Day_Name")["requests"].mean().reindex(DAY_ORDER).dropna().round(1)
    return out.rename("avg_requests_per_day").reset_index()


def daily_counts(d1=None, d2=None) -> pd.DataFrame:
    df = days_filter(analysis_table(), d1, d2)
    return df.groupby(["Day_Of_Month", "Report_Date"]).size().rename("requests").reset_index()


def duration_summary(d1=None, d2=None) -> dict:
    df = days_filter(analysis_table(), d1, d2)
    c = df[df["Is_Closed"] == 1]["Duration_Hours"]
    n = len(c)
    pct = lambda cond: round(100 * cond.sum() / n, 1) if n else float("nan")
    return {"closed_n": n,
            "same_minute": int((c == 0).sum()), "same_minute_pct": pct(c == 0),
            "under_1h": int((c < 1).sum()),
            "over_7d": int((c > 168).sum()), "over_7d_pct": pct(c > 168),
            "over_30d": int((c > 720).sum()), "over_90d": int((c > 2160).sum()),
            "median_hours": round(float(c.median()), 2) if n else float("nan"),
            "mean_hours": round(float(c.mean()), 2) if n else float("nan"),
            "percentiles": {q: round(float(c.quantile(q / 100)), 2) for q in (10, 25, 50, 75, 90, 95, 99)} if n else {}}


def duration_bands(d1=None, d2=None) -> pd.DataFrame:
    df = days_filter(analysis_table(), d1, d2)
    c = df[df["Is_Closed"] == 1]["Duration_Hours"]
    edges = [-0.001, 1, 24, 168, 720, 2160, float("inf")]
    labels = ["Under 1 hour", "1-24 hours", "1-7 days", "7-30 days", "30-90 days", "Over 90 days"]
    counts = pd.cut(c, bins=edges, labels=labels).value_counts().reindex(labels)
    out = pd.DataFrame({"band": labels, "requests": counts.to_numpy()})
    out["share_pct"] = (100 * out["requests"] / max(len(c), 1)).round(1)
    return out


def duration_histogram_values(d1=None, d2=None) -> pd.Series:
    df = days_filter(analysis_table(), d1, d2)
    return df[df["Is_Closed"] == 1]["Duration_Hours"]


def resolution_by(dim: str, d1=None, d2=None) -> pd.DataFrame:
    """Same columns as reports/stage4/resolution_by_*.csv: closed, mean_days, median_days, p90_days, pct_delayed_7d."""
    df = days_filter(analysis_table(), d1, d2)
    c = df[df["Is_Closed"] == 1].copy()
    c["days"] = c["Duration_Hours"] / 24.0
    g = c.groupby(dim)
    out = pd.DataFrame({
        "closed": g.size(),
        "mean_days": g["days"].mean().round(2),
        "median_days": g["days"].median().round(2),
        "p90_days": g["days"].quantile(0.9).round(2),
        "pct_delayed_7d": (100 * g["Delayed_7d"].mean()).round(2),
    })
    return out.reset_index()


def delay_by_time(d1=None, d2=None) -> dict[str, pd.DataFrame]:
    df = days_filter(analysis_table(), d1, d2)
    c = df[df["Is_Closed"] == 1]
    by_band = (100 * c.groupby("Hour_Band")["Delayed_7d"].mean()).reindex(HOUR_BAND_ORDER).round(1)
    by_day = (100 * c.groupby("Day_Name")["Delayed_7d"].mean()).reindex(DAY_ORDER).dropna().round(1)
    return {"hour_band": by_band.rename("pct_delayed").reset_index(), "weekday": by_day.rename("pct_delayed").reset_index()}


def recurrence_by(dim: str, d1=None, d2=None) -> pd.DataFrame:
    df = days_filter(analysis_table(), d1, d2)
    known = df[df["Is_Recurring"].notna()]
    g = known.groupby(dim)["Is_Recurring"]
    out = pd.DataFrame({"known_location_n": g.size(), "recurring_pct": (100 * g.mean()).round(1)})
    return out.sort_values("recurring_pct", ascending=False).reset_index()


def recurrence_overall(d1=None, d2=None) -> dict:
    df = days_filter(analysis_table(), d1, d2)
    known = df[df["Is_Recurring"].notna()]
    return {"n": int(len(known)), "pct": round(100 * known["Is_Recurring"].mean(), 2) if len(known) else float("nan")}


def open_share_by(dim: str, d1=None, d2=None) -> pd.DataFrame:
    df = days_filter(analysis_table(), d1, d2)
    status = query("SELECT Status_Name, Is_Open FROM Dim_Status")
    open_names = set(status.loc[status["Is_Open"] == 1, "Status_Name"])
    df = df.assign(_open=df["Status_Name"].isin(open_names).astype(int))
    out = (100 * df.groupby(dim)["_open"].mean()).round(2).rename("pct_open").reset_index()
    return out.sort_values("pct_open", ascending=False).reset_index(drop=True)


def category_borough_matrix(measure: str, d1=None, d2=None) -> pd.DataFrame:
    """measure: 'median_days' or 'pct_delayed' for Closed requests, category x borough."""
    df = days_filter(analysis_table(), d1, d2)
    c = df[(df["Is_Closed"] == 1) & (df["Borough_Name"] != "Unspecified")]
    if measure == "median_days":
        m = c.pivot_table(index="Category_Name", columns="Borough_Name", values="Duration_Hours", aggfunc="median") / 24.0
    elif measure == "pct_delayed":
        m = 100 * c.pivot_table(index="Category_Name", columns="Borough_Name", values="Delayed_7d", aggfunc="mean")
    else:
        raise ValueError(measure)
    return m.round(1)


def same_minute_by_agency(d1=None, d2=None) -> pd.DataFrame:
    df = days_filter(analysis_table(), d1, d2)
    c = df[df["Is_Closed"] == 1]
    out = (100 * c.groupby("Department_Code")["Closed_Same_Minute"].mean()).round(1)
    return out.rename("same_minute_pct").reset_index().sort_values("same_minute_pct", ascending=False)


def statistical_tests() -> pd.DataFrame:
    return pd.read_csv(S4 / "statistical_tests.csv")


# --------------------------------------------------------------------------------------------------
# OLAP tools (measures identical to olap/olap_queries.sql)
# --------------------------------------------------------------------------------------------------
OLAP_DIMENSIONS = {
    "Category group": "Category_Group", "Category": "Category_Name", "Complaint type": "Complaint_Type",
    "Descriptor": "Descriptor", "Agency": "Department_Code", "Borough": "Borough_Name",
    "ZIP code": "Incident_Zip", "Grid cell": "Grid_Cell_ID", "Weekday": "Day_Name",
    "Day type": "Weekend", "Day of month": "Day_Of_Month", "Week of year": "Week_Of_Year",
}
OLAP_HIERARCHIES = {   # top level first
    "Category": ["Category_Group", "Category_Name", "Complaint_Type", "Descriptor"],
    "Location": ["Borough_Name", "Incident_Zip", "Grid_Cell_ID"],
    "Time": ["Week_Of_Year", "Day_Of_Month"],
}


def _measures(g) -> pd.Series:
    n = len(g)
    closed = int(g["Is_Closed"].sum())
    dur = g["Duration_Hours"].dropna()
    return pd.Series({
        "requests": n, "closed": closed,
        "resolution_pct": round(100.0 * closed / n, 2) if n else np.nan,
        "avg_days": round(float(dur.mean()) / 24.0, 2) if len(dur) else np.nan,
    })


def olap_aggregate(df: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    """Requests, closed, resolution % and average resolution days, grouped by the given columns."""
    if not by:
        return _measures(df).to_frame().T.astype({"requests": int, "closed": int})
    rows = []
    for key, g in df.groupby(by, dropna=False, sort=False):
        key = key if isinstance(key, tuple) else (key,)
        rows.append({**dict(zip(by, key)), **_measures(g).to_dict()})
    out = pd.DataFrame(rows)
    out[["requests", "closed"]] = out[["requests", "closed"]].astype(int)
    return out.sort_values("requests", ascending=False).reset_index(drop=True)


def olap_filter(df: pd.DataFrame, filters: dict[str, list]) -> pd.DataFrame:
    """Slice (one column, one member) and dice (several columns, several members) are the same filter."""
    for col, members in filters.items():
        if members:
            df = df[df[col].isin(members)]
    return df


def olap_rollup(df: pd.DataFrame, hierarchy: str, level_col: str) -> pd.DataFrame:
    """Aggregate at one level of a hierarchy plus the grand total (apex)."""
    levels = OLAP_HIERARCHIES[hierarchy]
    if level_col not in levels:
        raise ValueError(level_col)
    body = olap_aggregate(df, [level_col])
    apex = olap_aggregate(df, [])
    apex.insert(0, level_col, "ALL")
    return pd.concat([body, apex], ignore_index=True)


def olap_drill(df: pd.DataFrame, hierarchy: str, chosen: list) -> tuple[str, pd.DataFrame]:
    """Drill down: `chosen` holds the members picked at the upper levels; returns the next level's table."""
    levels = OLAP_HIERARCHIES[hierarchy]
    depth = len(chosen)
    if depth >= len(levels):
        raise ValueError("already at the lowest level")
    sub = df
    for col, member in zip(levels, chosen):
        sub = sub[sub[col] == member]
    if levels[depth] == "Grid_Cell_ID":
        sub = sub[sub["Location_Known"] == 1]
    return levels[depth], olap_aggregate(sub, [levels[depth]])


def olap_pivot(df: pd.DataFrame, rows: str, cols: str, measure: str) -> pd.DataFrame:
    """Pivot: rows x columns for one measure, with totals. measure in requests, closed, resolution_pct, avg_days."""
    if measure == "requests":
        t = df.pivot_table(index=rows, columns=cols, values="Report_ID", aggfunc="count", margins=True, margins_name="Total", fill_value=0)
    elif measure == "closed":
        t = df.pivot_table(index=rows, columns=cols, values="Is_Closed", aggfunc="sum", margins=True, margins_name="Total", fill_value=0)
    elif measure == "resolution_pct":
        t = 100 * df.pivot_table(index=rows, columns=cols, values="Is_Closed", aggfunc="mean", margins=True, margins_name="Total")
    elif measure == "avg_days":
        t = df.pivot_table(index=rows, columns=cols, values="Duration_Hours", aggfunc="mean", margins=True, margins_name="Total") / 24.0
    else:
        raise ValueError(measure)
    return t.round(2) if measure in ("resolution_pct", "avg_days") else t


# --------------------------------------------------------------------------------------------------
# Maps
# --------------------------------------------------------------------------------------------------
def map_points(d1=None, d2=None, categories=None, boroughs=None, zips=None) -> pd.DataFrame:
    df = days_filter(analysis_table(), d1, d2)
    df = df[df["Location_Known"] == 1]
    if categories:
        df = df[df["Category_Name"].isin(categories)]
    if boroughs:
        df = df[df["Borough_Name"].isin(boroughs)]
    if zips:
        df = df[df["Incident_Zip"].astype(str).isin([str(z) for z in zips])]
    return df[["Latitude", "Longitude", "Category_Name", "Category_Short", "Borough_Name", "Incident_Zip"]]


def location_coverage(d1=None, d2=None) -> dict:
    df = days_filter(analysis_table(), d1, d2)
    known = int((df["Location_Known"] == 1).sum())
    return {"total": int(len(df)), "with_coordinates": known,
            "missing_pct": round(100 * (1 - known / len(df)), 1) if len(df) else float("nan")}


def hotspots(categories=None, boroughs=None) -> pd.DataFrame:
    """The 68 saved DBSCAN hotspots. Filtering uses only the saved category and borough of each hotspot."""
    h = pd.read_csv(S5 / "spatial_hotspots_dbscan.csv")
    h["category_short"] = h["main_category"].map(CATEGORY_SHORT)
    if categories:
        h = h[h["main_category"].isin(categories)]
    if boroughs:
        h = h[h["borough"].isin(boroughs)]
    return h.sort_values("requests", ascending=False).reset_index(drop=True)


# --------------------------------------------------------------------------------------------------
# Stage 5 saved results (Data Mining page)
# --------------------------------------------------------------------------------------------------
def model_comparison() -> pd.DataFrame:
    return pd.read_csv(S5 / "classification_model_comparison.csv")


def model_robustness() -> pd.DataFrame:
    return pd.read_csv(S5 / "classification_robustness.csv")


def feature_importance() -> pd.DataFrame:
    d = pd.read_csv(S5 / "classification_permutation_importance.csv")
    return d.rename(columns={"Unnamed: 0": "feature"})


def risk_segments() -> pd.DataFrame:
    return pd.read_csv(S5 / "delay_risk_segments.csv")


def association_rules(strong: bool = True) -> pd.DataFrame:
    return pd.read_csv(S5 / ("association_rules_strong.csv" if strong else "association_rules_all_target_rules.csv"))


def figure_path(stage: int, name: str) -> Path:
    return (FIG4 if stage == 4 else FIG5) / name
