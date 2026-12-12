"""TRANSFORM step: scope, clean, standardize, validate and derive fields for real NYC 311 data.

Input : raw DataFrame (all text, from extract.py) + reference tables
Output: cleaned DataFrame (one row per in-scope 311 request, fact-ready), reject log,
        audit log, out-of-scope summary, statistics for the reports.

Rule ids (Section 2.8 of the Stage 2 report)
  1 unique request id            2 complaint-type scope / category   3 valid created date + period
  4 valid closed date            5 logical date order                6 valid coordinates
  7 standard borough             8 valid ZIP code                    9 valid status
 10 status / closed_date consistency   11 agency validity            12 missing-values policy
 13 resolution-time outliers (flag only)   14 referential integrity (load.py)   15 reconciliation

Row accounting:  raw = cleaned + rejected + dropped exact duplicates + out of scope.
Out-of-scope rows are summarised by complaint type (out_of_scope_summary.csv) instead of being
listed one by one in the reject log.
"""
import re

import numpy as np
import pandas as pd

import config

RULES = {
    1: "Unique request ID", 2: "Complaint-type scope and category mapping", 3: "Valid created date and period",
    4: "Valid closed date", 5: "Logical date order", 6: "Valid coordinates", 7: "Standard borough",
    8: "Valid ZIP code", 9: "Valid status", 10: "Status-closed date consistency", 11: "Agency validity",
    12: "Missing values policy", 13: "Resolution-time outliers", 14: "Referential integrity",
    15: "Reconciliation",
}


def norm(value):
    if value is None or pd.isna(value):
        return ""
    return re.sub(r"[^a-z0-9]+", " ", str(value).lower()).strip()


class Cleaner:
    """Working table + logs; every removal is logged with its rule."""

    def __init__(self, df):
        self.df = df
        self.rejects, self.audit = [], []

    def _log(self, target, rows, rule, action, detail):
        for idx, r in rows.iterrows():
            d = detail[idx] if isinstance(detail, pd.Series) else detail
            target.append({"Report_ID": r.get("unique_key"), "Source_System": r.get("Source_System"),
                           "Source_Row": r.get("Source_Row"), "Rule_ID": rule,
                           "Rule_Name": RULES[rule], "Action": action, "Detail": d})

    def reject(self, mask, rule, detail, action="REJECTED"):
        mask = mask.fillna(False)
        if mask.any():
            self._log(self.rejects, self.df[mask], rule, action, detail)
            self.df = self.df[~mask]

    def note(self, mask, rule, action, detail):
        mask = mask.fillna(False)
        if mask.any():
            self._log(self.audit, self.df[mask], rule, action, detail)


def transform(raw, refs):
    stats = {"raw_rows": int(len(raw))}
    c = Cleaner(raw.copy())

    # -- Standardize text: trim, collapse spaces, empty -> missing ----------------------------
    for col in config.RAW_COLUMNS:
        c.df[col] = c.df[col].astype(str).str.strip().str.replace(r"\s+", " ", regex=True)
    c.df = c.df.replace("", np.nan)

    # -- Rule 12 / 1: mandatory key, exact duplicates -------------------------------------------
    c.reject(c.df["unique_key"].isna() | ~c.df["unique_key"].fillna("x").str.fullmatch(r"\d+"), 12,
             "Missing or non-numeric unique_key")
    c.reject(c.df["unique_key"].duplicated(keep="first"), 1, "Duplicate unique_key (first occurrence kept)",
             action="DROPPED_EXACT_DUPLICATE")

    # -- Rule 2: scope filter and category mapping ----------------------------------------------------
    cat_ref = refs["category_ref"].set_index("Category_Code")
    cmap = {norm(k): v for k, v in zip(refs["category_map"].Complaint_Type, refs["category_map"].Category_Code)}
    c.df["Category_Code"] = c.df["complaint_type"].map(lambda v: cmap.get(norm(v)))
    out = c.df["Category_Code"].isna()
    scope = (c.df[out].groupby(["agency", "complaint_type"], dropna=False).size()
             .reset_index(name="Records").sort_values("Records", ascending=False))
    stats["out_of_scope_rows"] = int(out.sum())
    stats["out_of_scope_complaint_types"] = int(scope["complaint_type"].nunique())
    c.df = c.df[~out].copy()
    stats["in_scope_rows"] = int(len(c.df))
    c.df["Category_Name"] = c.df["Category_Code"].map(cat_ref["Category_Name"])
    c.df["Category_Group"] = c.df["Category_Code"].map(cat_ref["Category_Group"])
    c.df["Descriptor"] = c.df["descriptor"].fillna(config.UNKNOWN_DESCRIPTOR)
    stats["descriptor_missing_filled"] = int(c.df["descriptor"].isna().sum())

    # -- Rules 3, 4, 5: dates -----------------------------------------------------------------------------
    start, end = pd.Timestamp(config.EXPECTED_PERIOD_START), pd.Timestamp(config.EXPECTED_PERIOD_END)
    c.df["Reported_Time"] = pd.to_datetime(c.df["created_date"], format=config.DATE_FORMAT, errors="coerce")
    c.df["Closed_Raw"] = pd.to_datetime(c.df["closed_date"], format=config.DATE_FORMAT, errors="coerce")
    c.reject(c.df["Reported_Time"].isna(), 3, c.df["created_date"].map(lambda v: f"Missing or unparseable created_date: {v!r}"))
    c.reject((c.df["Reported_Time"] < start) | (c.df["Reported_Time"] > end), 3,
             f"created_date outside {config.EXPECTED_PERIOD_START[:10]} to {config.EXPECTED_PERIOD_END[:10]}")
    c.reject(c.df["closed_date"].notna() & c.df["Closed_Raw"].isna(), 4,
             c.df["closed_date"].map(lambda v: f"Unparseable closed_date: {v!r}"))

    # -- Rule 6: coordinates -------------------------------------------------------------------------------------
    lat = pd.to_numeric(c.df["latitude"], errors="coerce")
    lon = pd.to_numeric(c.df["longitude"], errors="coerce")
    both_missing = c.df["latitude"].isna() & c.df["longitude"].isna()
    reason = pd.Series(np.select(
        [~both_missing & (c.df["latitude"].isna() | c.df["longitude"].isna()),
         ~both_missing & (lat.isna() | lon.isna()),
         ~both_missing & ((lat.abs() > 90) | (lon.abs() > 180)),
         ~both_missing & (lat == 0) & (lon == 0),
         ~both_missing & ~(lat.between(*config.NYC_LAT_RANGE) & lon.between(*config.NYC_LON_RANGE))],
        ["Only one of latitude/longitude present", "Non-numeric coordinates", "Coordinates outside the global range",
         "Placeholder coordinates (0, 0)", "Coordinates outside the New York City bounding box"], default=""),
        index=c.df.index)
    c.reject(reason != "", 6, reason)
    lat = pd.to_numeric(c.df["latitude"], errors="coerce")
    lon = pd.to_numeric(c.df["longitude"], errors="coerce")
    unknown_loc = lat.isna()
    c.note(unknown_loc, 6, "KEPT_UNKNOWN_LOCATION", "No coordinates in source; kept with Grid_Cell_ID UNKNOWN")
    stats["unknown_location_rows"] = int(unknown_loc.sum())
    d = config.GRID_DECIMALS
    glat, glon = lat.round(d), lon.round(d)
    c.df["Report_Latitude"], c.df["Report_Longitude"] = lat, lon
    c.df["Cell_Center_Latitude"], c.df["Cell_Center_Longitude"] = glat, glon
    c.df["Grid_Cell_ID"] = (glat.map(lambda x: f"{x:.{d}f}") + "_" + glon.map(lambda x: f"{x:.{d}f}")).where(~unknown_loc, config.UNKNOWN_CELL)

    # -- Rule 7: borough ----------------------------------------------------------------------------------------------
    bmap = dict(zip(refs["borough_ref"].Raw_Value, refs["borough_ref"].Borough_Name))
    c.df["Borough_Name"] = c.df["borough"].map(lambda v: bmap.get(v) if pd.notna(v) else None)
    c.reject(c.df["Borough_Name"].isna(), 7, c.df["borough"].map(lambda v: f"Missing or unknown borough: {v!r}"))
    stats["borough_unspecified_rows"] = int((c.df["Borough_Name"] == "Unspecified").sum())

    # -- Rule 8: ZIP code -------------------------------------------------------------------------------------------------
    zip_ok = c.df["incident_zip"].fillna("").str.fullmatch(r"\d{5}")
    c.note(c.df["incident_zip"].notna() & ~zip_ok, 8, "CORRECTED", "incident_zip is not 5 digits; set to Unknown")
    c.df["Incident_Zip"] = c.df["incident_zip"].where(zip_ok, config.UNKNOWN_ZIP)
    stats["zip_unknown_rows"] = int((c.df["Incident_Zip"] == config.UNKNOWN_ZIP).sum())

    # -- Rule 9: status ------------------------------------------------------------------------------------------------------
    smap = {norm(k): v for k, v in zip(refs["status_map"].Raw_Value, refs["status_map"].Status_Name)}
    c.df["Status_Name"] = c.df["status"].map(lambda v: smap.get(norm(v)))
    c.reject(c.df["Status_Name"].isna(), 9, c.df["status"].map(lambda v: f"Missing or unrecognized status: {v!r}"))

    # -- Rules 5 and 10: closed_date vs status ---------------------------------------------------------------------------------
    is_closed = c.df["Status_Name"] == "Closed"
    c.reject(is_closed & c.df["Closed_Raw"].notna() & (c.df["Closed_Raw"] < c.df["Reported_Time"]), 5,
             "closed_date earlier than created_date for a Closed request")
    is_closed = c.df["Status_Name"] == "Closed"
    ignore = ~is_closed & c.df["Closed_Raw"].notna()
    c.note(ignore, 10, "CORRECTED", c.df["Status_Name"].map(lambda s: f"closed_date ignored because status is {s}, not Closed"))
    stats["closed_date_ignored_non_closed"] = int(ignore.sum())
    nodate = is_closed & c.df["Closed_Raw"].isna()
    c.note(nodate, 10, "FLAGGED", "Status Closed but closed_date missing; resolution time unknown (kept)")
    stats["closed_without_date"] = int(nodate.sum())
    c.df["Resolved_Time"] = c.df["Closed_Raw"].where(is_closed)
    dur = ((c.df["Resolved_Time"] - c.df["Reported_Time"]).dt.total_seconds() / 3600).round(2)
    c.df["Resolution_Duration_Hours"] = dur
    zero = dur == 0
    c.note(zero, 5, "FLAGGED", "closed_date equals created_date (zero duration, kept)")
    stats["zero_duration_rows"] = int(zero.sum())

    # -- Rule 11: agency -----------------------------------------------------------------------------------------------------------
    c.reject(c.df["agency"].isna() | c.df["agency_name"].isna(), 11, "Missing agency code or agency name")
    c.df["Agency_Code"] = c.df["agency"].str.upper()
    c.df["Agency_Name"] = c.df["agency_name"]

    # -- Rule 13: resolution-time outliers (flag, keep) --------------------------------------------------------------------------------------
    for code, g in c.df.groupby("Category_Code"):
        v = g["Resolution_Duration_Hours"].dropna()
        if len(v) < 4:
            continue
        q1, q3 = v.quantile([0.25, 0.75])
        hi = q3 + config.DURATION_OUTLIER_IQR_MULT * (q3 - q1)
        m = (c.df["Category_Code"] == code) & (c.df["Resolution_Duration_Hours"] > hi)
        c.note(m, 13, "FLAGGED", f"Resolution time above Q3 + {config.DURATION_OUTLIER_IQR_MULT} x IQR for category {code} ({hi:.1f} h); kept")
        stats[f"duration_outliers_flagged_{code}"] = int(m.sum())
    stats["rows_after_validation"] = int(len(c.df))

    # -- Recurrence: same category at the same grid cell closed within the previous N days ---------------------------------------------------------
    df = c.df.sort_values(["Category_Code", "Grid_Cell_ID", "Reported_Time", "unique_key"]).copy()
    win = pd.Timedelta(days=config.RECURRENCE_WINDOW_DAYS)
    df["Is_Recurring"] = pd.array([pd.NA] * len(df), dtype="Int64")
    known = df["Grid_Cell_ID"] != config.UNKNOWN_CELL
    df.loc[known, "Is_Recurring"] = 0
    for (_, cell), g in df[known].groupby(["Category_Code", "Grid_Cell_ID"], sort=False):
        if len(g) < 2:
            continue
        prior = []
        for i, t, r in zip(g.index, g["Reported_Time"], g["Resolved_Time"]):
            if any(p <= t and (t - p) <= win for p in prior):
                df.at[i, "Is_Recurring"] = 1
            if pd.notna(r):
                prior.append(r)

    # -- Helper fields and final layout --------------------------------------------------------------------------------------------------------------------
    df["Report_Hour"] = df["Reported_Time"].dt.hour
    df["Report_Date_Key"] = df["Reported_Time"].dt.strftime("%Y%m%d").astype(int)
    df["Resolution_Date_Key"] = df["Resolved_Time"].dt.strftime("%Y%m%d").fillna("0").astype(int)
    df["Issue_Count"] = 1
    cleaned = pd.DataFrame({
        "Report_ID": df["unique_key"], "Source_System": df["Source_System"],
        "Category_Code": df["Category_Code"], "Category_Name": df["Category_Name"],
        "Category_Group": df["Category_Group"], "Complaint_Type": df["complaint_type"], "Descriptor": df["Descriptor"],
        "Department_Code": df["Agency_Code"], "Department_Name": df["Agency_Name"],
        "Borough_Name": df["Borough_Name"], "Incident_Zip": df["Incident_Zip"], "Grid_Cell_ID": df["Grid_Cell_ID"],
        "Cell_Center_Latitude": df["Cell_Center_Latitude"], "Cell_Center_Longitude": df["Cell_Center_Longitude"],
        "Report_Latitude": df["Report_Latitude"], "Report_Longitude": df["Report_Longitude"],
        "Reported_Time": df["Reported_Time"], "Resolved_Time": df["Resolved_Time"], "Report_Hour": df["Report_Hour"],
        "Report_Date_Key": df["Report_Date_Key"], "Resolution_Date_Key": df["Resolution_Date_Key"],
        "Status_Name": df["Status_Name"], "Issue_Count": df["Issue_Count"],
        "Resolution_Duration_Hours": df["Resolution_Duration_Hours"], "Is_Recurring": df["Is_Recurring"],
    }).sort_values(["Reported_Time", "Report_ID"]).reset_index(drop=True)

    cols = ["Report_ID", "Source_System", "Source_Row", "Rule_ID", "Rule_Name", "Action", "Detail"]
    reject_log = pd.DataFrame(c.rejects, columns=cols)
    audit_log = pd.DataFrame(c.audit, columns=cols)

    actions = reject_log["Action"].value_counts().to_dict()
    stats.update({"rejected_rows": int(actions.get("REJECTED", 0)),
                  "dropped_exact_duplicates": int(actions.get("DROPPED_EXACT_DUPLICATE", 0)),
                  "cleaned_rows": int(len(cleaned))})
    stats["reconciles"] = (stats["raw_rows"] == stats["cleaned_rows"] + stats["rejected_rows"]
                           + stats["dropped_exact_duplicates"] + stats["out_of_scope_rows"])
    if not stats["reconciles"]:
        raise RuntimeError(f"Row reconciliation failed: {stats}")
    return cleaned, reject_log, audit_log, scope, stats


if __name__ == "__main__":
    from extract import extract
    raw, refs = extract()
    cleaned, rej, aud, scope, st = transform(raw, refs)
    print(f"raw={st['raw_rows']:,} in_scope={st['in_scope_rows']:,} cleaned={len(cleaned):,} "
          f"rejected={st['rejected_rows']:,} audit={len(aud):,} reconciles={st['reconciles']}")
