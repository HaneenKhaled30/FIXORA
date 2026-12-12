# %% [markdown]
# # FIXORA Stage 4: Exploratory & Statistical Analysis (Python)
# Data: the FIXORA star schema (`database/fixora_dw.sqlite`), real NYC 311 requests, January 2025, FIXORA scope.
# Run from the project root:  `python analysis/stage4_eda.py`  (writes figures, tables and the mining feature file).

# %% Setup
import sqlite3
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats

warnings.filterwarnings("ignore")
ROOT = Path.cwd()
if not (ROOT / "database").exists():            # allow running from analysis/
    ROOT = Path(__file__).resolve().parents[1] if "__file__" in globals() else ROOT
DB = ROOT / "database" / "fixora_dw.sqlite"
FIG = ROOT / "figures" / "stage4"
OUT = ROOT / "reports" / "stage4"
MINING = ROOT / "data" / "mining"
for p in (FIG, OUT, MINING):
    p.mkdir(parents=True, exist_ok=True)

sns.set_theme(style="whitegrid", context="notebook")
PALETTE = sns.color_palette("deep")
DELAY_HOURS = 168          # 7-day reporting threshold (team choice, not an agency target)
_SAVED = []                # figure paths written by save_fig (used by the notebook builder)


def save_fig(name):
    path = FIG / f"{name}.png"
    plt.tight_layout()
    plt.savefig(path, dpi=130)
    _SAVED.append(path)
    plt.close("all")


def cramers_v(x, y):
    t = pd.crosstab(x, y)
    chi2 = stats.chi2_contingency(t, correction=False)[0]
    n = t.values.sum()
    return float(np.sqrt(chi2 / (n * (min(t.shape) - 1))))


# %% 1. Load the warehouse (star schema -> one analysis table)
QUERY = """
SELECT f.Report_ID, f.Reported_Time, f.Resolved_Time, f.Report_Hour,
       f.Report_Latitude AS Latitude, f.Report_Longitude AS Longitude,
       f.Resolution_Duration_Hours, f.Is_Recurring,
       d.Day_Name, d.Day_Of_Month, d.Week_Of_Year, d.Is_Weekend,
       l.Borough_Name, l.Incident_Zip, l.Grid_Cell_ID,
       c.Category_Code, c.Category_Name, c.Category_Group, c.Complaint_Type, c.Descriptor,
       dp.Department_Code, s.Status_Name, s.Is_Open, s.Is_Resolved
FROM Fact_Urban_Issues f
JOIN Dim_Date d            ON d.Date_Key = f.Report_Date_Key
JOIN Dim_Location l        ON l.Location_Key = f.Location_Key
JOIN Dim_Issue_Category c  ON c.Category_Key = f.Category_Key
JOIN Dim_Department dp     ON dp.Department_Key = f.Department_Key
JOIN Dim_Status s          ON s.Status_Key = f.Status_Key
"""
con = sqlite3.connect(DB)
df = pd.read_sql_query(QUERY, con, parse_dates=["Reported_Time", "Resolved_Time"])
con.close()
csv = pd.read_csv(ROOT / "data" / "cleaned" / "fixora_issues_cleaned.csv")
assert len(df) == len(csv) == 35164 and set(df.Report_ID.astype(str)) == set(csv.Report_ID.astype(str)), "warehouse and cleaned CSV differ"
print(f"Rows: {len(df):,}   Columns: {df.shape[1]}   (warehouse matches the cleaned CSV on Report_ID)")
print(f"Period: {df.Reported_Time.min()}  to  {df.Reported_Time.max()}")

# %% 2. Data overview and missing values
miss = df.isna().sum()
miss = miss[miss > 0].to_frame("missing")
miss["pct"] = (100 * miss["missing"] / len(df)).round(2)
print(miss)
print("\nStatus counts:\n", df.Status_Name.value_counts())

closed = df[df.Is_Resolved == 1].copy()
dur = closed.Resolution_Duration_Hours
print(f"\nClosed requests: {len(closed):,}   with duration: {dur.notna().sum():,}")
print(dur.describe(percentiles=[.1, .25, .5, .75, .9, .95, .99]).round(2))
print(f"\nSkewness of duration: {stats.skew(dur.dropna()):.1f}   (strongly right-skewed -> use median / log scale)")
zero = (dur == 0).sum()
print(f"Closed in the same minute as created (duration = 0 h): {zero:,} ({100*zero/len(dur):.1f}% of closed)")
print(f"Closed in under 1 hour: {(dur < 1).sum():,}   Longer than 7 days: {(dur > DELAY_HOURS).sum():,} ({100*(dur > DELAY_HOURS).mean():.1f}%)")
print(f"Longer than 30 days: {(dur > 720).sum():,}   Longer than 90 days: {(dur > 2160).sum():,}")
print("\nSame-minute closures by agency (share of that agency's closed):")
print((closed.assign(z=dur == 0).groupby("Department_Code").z.mean() * 100).round(1))
print("\nSame-minute closures, top complaint types:")
print(closed[dur == 0].Complaint_Type.value_counts().head(5))

# %% 3. Univariate: what is requested, where, by whom
fig, ax = plt.subplots(1, 3, figsize=(17, 4.6))
for a, col, title in zip(ax, ["Category_Name", "Borough_Name", "Department_Code"], ["Category", "Borough", "Agency"]):
    vc = df[col].value_counts()
    sns.barplot(x=vc.values, y=vc.index, ax=a, color=PALETTE[0])
    a.set_title(f"Requests by {title}")
    a.set_xlabel("requests"); a.set_ylabel("")
    for i, v in enumerate(vc.values):
        a.text(v, i, f" {v:,} ({100*v/len(df):.1f}%)", va="center", fontsize=8)
    a.set_xlim(0, vc.max() * 1.35)
save_fig("01_requests_by_category_borough_agency")
print(df.Category_Name.value_counts(normalize=True).mul(100).round(1))
print(df.Complaint_Type.value_counts().head(10))
print(df.Descriptor.value_counts().head(10))

# %% 4. Time patterns: day, weekday, hour
daily = df.groupby(df.Reported_Time.dt.date).size()
daily.index = pd.to_datetime(daily.index)
fig, ax = plt.subplots(1, 3, figsize=(17, 4.4))
colors = ["#c44e52" if d.dayofweek >= 5 else PALETTE[0] for d in daily.index]
ax[0].bar(daily.index, daily.values, color=colors)
ax[0].set_title("Requests per day (red = weekend)"); ax[0].tick_params(axis="x", rotation=45)
WEEK = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
wd = df.groupby("Day_Name").size().reindex(WEEK)
wd_days = daily.groupby(daily.index.day_name()).size().reindex(WEEK)
(wd / wd_days).plot.bar(ax=ax[1], color=PALETTE[0]); ax[1].set_title("Average requests per day, by weekday")
ax[1].set_xlabel("")
hr = df.Report_Hour.value_counts().sort_index()
ax[2].bar(hr.index, hr.values, color=PALETTE[0]); ax[2].set_title("Requests by hour of creation"); ax[2].set_xlabel("hour")
save_fig("02_time_patterns")
print("Daily requests: min %d, mean %.0f, max %d" % (daily.min(), daily.mean(), daily.max()))
print("Average per day by weekday:\n", (wd / wd_days).round(0))
print(f"Share of requests created 07:00-16:59: {100*df.Report_Hour.between(7, 16).mean():.1f}%")
print(f"Peak hour: {hr.idxmax()}:00 with {hr.max():,} requests")

# %% 5. Resolution time distribution
fig, ax = plt.subplots(1, 3, figsize=(17, 4.6))
d = dur.dropna()
ax[0].hist(d.clip(upper=1000), bins=60, color=PALETTE[0]); ax[0].set_title("Resolution time (hours, clipped at 1,000)")
ax[0].set_xlabel("hours")
ax[1].hist(np.log10(d + 1), bins=60, color=PALETTE[0]); ax[1].axvline(np.log10(DELAY_HOURS + 1), color="#c44e52", ls="--")
ax[1].set_title("log10(hours + 1): near-bell shape\n(red line = 7 days)"); ax[1].set_xlabel("log10(hours + 1)")
for cat, g in closed.dropna(subset=["Resolution_Duration_Hours"]).groupby("Category_Name"):
    x = np.sort(g.Resolution_Duration_Hours.values); ax[2].plot(x, np.arange(1, len(x) + 1) / len(x), label=cat)
ax[2].set_xscale("symlog", linthresh=1); ax[2].axvline(DELAY_HOURS, color="grey", ls="--")
ax[2].set_title("Share closed within X hours (ECDF) by category"); ax[2].set_xlabel("hours (log scale)"); ax[2].legend(fontsize=7)
save_fig("03_resolution_time_distribution")

# %% 6. Resolution time by category / agency / borough
cd = closed.dropna(subset=["Resolution_Duration_Hours"]).copy()
cd["Delayed_7d"] = (cd.Resolution_Duration_Hours > DELAY_HOURS).astype(int)
cd["Days"] = cd.Resolution_Duration_Hours / 24


def summary(col):
    g = cd.groupby(col)
    t = pd.DataFrame({"closed": g.size(), "mean_days": g.Days.mean(), "median_days": g.Days.median(),
                      "p90_days": g.Days.quantile(.9), "pct_delayed_7d": 100 * g.Delayed_7d.mean()})
    return t.sort_values("median_days", ascending=False).round(2)


tabs = {c: summary(c) for c in ["Category_Name", "Department_Code", "Borough_Name"]}
for c, t in tabs.items():
    print(f"\n--- by {c} ---"); print(t)
    t.to_csv(OUT / f"resolution_by_{c.lower()}.csv")

fig, ax = plt.subplots(1, 3, figsize=(17, 5))
for a, col in zip(ax, ["Category_Name", "Department_Code", "Borough_Name"]):
    order = tabs[col].index
    sns.boxplot(data=cd, y=col, x=np.log10(cd.Resolution_Duration_Hours + 1), order=order, ax=a, color=PALETTE[0], fliersize=1)
    a.axvline(np.log10(DELAY_HOURS + 1), color="#c44e52", ls="--"); a.set_xlabel("log10(hours + 1)"); a.set_ylabel("")
    a.set_title(f"Resolution time by {col.split('_')[0].lower()}")
save_fig("04_resolution_by_category_agency_borough")

# %% 7. Category x Borough heatmaps (median days, share delayed, volume)
bo = cd[cd.Borough_Name != "Unspecified"]
fig, ax = plt.subplots(1, 3, figsize=(19, 4.8))
pv_med = bo.pivot_table(index="Category_Name", columns="Borough_Name", values="Days", aggfunc="median")
pv_del = bo.pivot_table(index="Category_Name", columns="Borough_Name", values="Delayed_7d", aggfunc="mean") * 100
pv_n = bo.pivot_table(index="Category_Name", columns="Borough_Name", values="Days", aggfunc="size")
sns.heatmap(pv_med, annot=True, fmt=".1f", cmap="YlOrRd", ax=ax[0], cbar=False); ax[0].set_title("Median resolution days")
sns.heatmap(pv_del, annot=True, fmt=".0f", cmap="YlOrRd", ax=ax[1], cbar=False); ax[1].set_title("% closed after more than 7 days")
sns.heatmap(pv_n, annot=True, fmt=",d", cmap="Blues", ax=ax[2], cbar=False); ax[2].set_title("Closed requests (n)")
for a in ax: a.set_xlabel(""); a.set_ylabel("")
ax[1].set_yticklabels([]); ax[2].set_yticklabels([])
save_fig("05_category_borough_heatmaps")
print("Median days (Category x Borough):\n", pv_med.round(1))
print("\n% delayed:\n", pv_del.round(1))

# %% 8. When is a request created vs how long does it take?
fig, ax = plt.subplots(1, 3, figsize=(17, 4.4))
cd["Hour_Band"] = pd.cut(cd.Report_Hour, [-1, 5, 11, 17, 23], labels=["00-05", "06-11", "12-17", "18-23"])
h = cd.groupby("Report_Hour").Delayed_7d.mean() * 100
ax[0].plot(h.index, h.values, marker="o"); ax[0].set_title("% delayed (>7 days) by hour of creation"); ax[0].set_xlabel("hour")
wdd = cd.groupby("Day_Name").Delayed_7d.mean().reindex(WEEK) * 100
wdd.plot.bar(ax=ax[1], color=PALETTE[0]); ax[1].set_title("% delayed by weekday of creation"); ax[1].set_xlabel("")
dm = cd.groupby("Day_Of_Month").Delayed_7d.mean() * 100
ax[2].plot(dm.index, dm.values, marker="o"); ax[2].set_title("% delayed by day of month of creation"); ax[2].set_xlabel("day of month")
save_fig("06_delay_by_time_of_creation")
print("% delayed by hour band:\n", (cd.groupby("Hour_Band").Delayed_7d.mean() * 100).round(1))
print("% delayed by weekday:\n", wdd.round(1))

# %% 9. Open requests and recurrence
df["Is_Open_Flag"] = df.Is_Open.astype(int)
op = df.groupby("Category_Name").Is_Open_Flag.mean().mul(100).round(2).sort_values(ascending=False)
op_b = df[df.Borough_Name != "Unspecified"].groupby("Borough_Name").Is_Open_Flag.mean().mul(100).round(2).sort_values(ascending=False)
print("% still open by category:\n", op); print("\n% still open by borough:\n", op_b)
rec = df.dropna(subset=["Is_Recurring"])
rc = rec.groupby("Category_Name").Is_Recurring.mean().mul(100).round(1).sort_values(ascending=False)
rb = rec[rec.Borough_Name != "Unspecified"].groupby("Borough_Name").Is_Recurring.mean().mul(100).round(1).sort_values(ascending=False)
print("\nRecurring rate % by category:\n", rc); print("\nRecurring rate % by borough:\n", rb)
print(f"\nOverall recurring rate (known locations): {100*rec.Is_Recurring.mean():.2f}%  (n = {len(rec):,})")
fig, ax = plt.subplots(1, 3, figsize=(17, 4.4))
sns.barplot(x=op.values, y=op.index, ax=ax[0], color=PALETTE[1]); ax[0].set_title("% of requests still open, by category"); ax[0].set_ylabel("")
sns.barplot(x=rc.values, y=rc.index, ax=ax[1], color=PALETTE[2]); ax[1].set_title("Recurring rate % by category"); ax[1].set_ylabel("")
sns.barplot(x=rb.values, y=rb.index, ax=ax[2], color=PALETTE[2]); ax[2].set_title("Recurring rate % by borough"); ax[2].set_ylabel("")
save_fig("07_open_and_recurring")

# %% 10. Spatial view
geo = df.dropna(subset=["Latitude", "Longitude"])
fig, ax = plt.subplots(1, 2, figsize=(15, 6.2))
for (cat, g), col in zip(geo.groupby("Category_Name"), PALETTE):
    ax[0].scatter(g.Longitude, g.Latitude, s=2, alpha=.35, color=col, label=cat)
ax[0].set_title("Requests by location and category"); ax[0].legend(markerscale=6, fontsize=7); ax[0].set_aspect(1.3)
hb = ax[1].hexbin(geo.Longitude, geo.Latitude, gridsize=70, cmap="magma_r", mincnt=1); ax[1].set_aspect(1.3)
ax[1].set_title("Request density (hexagonal bins)"); plt.colorbar(hb, ax=ax[1], label="requests")
save_fig("08_spatial")
cells = geo[geo.Grid_Cell_ID != "UNKNOWN"].groupby("Grid_Cell_ID").size()
print(f"Requests with coordinates: {len(geo):,} ({100*len(geo)/len(df):.1f}%)   grid cells: {len(cells):,}")
print(f"Median requests per grid cell: {cells.median():.0f}   cells with 5+ requests: {(cells >= 5).sum():,}   max: {cells.max()}")
print("Top 5 grid cells:\n", cells.sort_values(ascending=False).head(5))
top_zip = df.groupby(["Borough_Name", "Incident_Zip"]).size().sort_values(ascending=False).head(8)
print("\nTop ZIP codes:\n", top_zip)

# %% 11. Statistical tests (effect sizes matter more than p-values: n is large, so p is almost always tiny)
rows = []
cd["LogDur"] = np.log1p(cd.Resolution_Duration_Hours)


def kruskal_row(col, data=cd):
    groups = [g.LogDur.values for _, g in data.groupby(col) if len(g) >= 30]
    H, p = stats.kruskal(*groups)
    k, n = len(groups), sum(len(g) for g in groups)
    rows.append(("Kruskal-Wallis: log duration ~ " + col, f"H = {H:,.0f}", p, f"epsilon^2 = {(H - k + 1) / (n - k):.3f}"))


for c in ["Category_Name", "Complaint_Type", "Department_Code", "Borough_Name", "Hour_Band", "Day_Name"]:
    kruskal_row(c, cd[cd.Borough_Name != "Unspecified"] if c == "Borough_Name" else cd)
U, p = stats.mannwhitneyu(cd[cd.Is_Weekend == 1].LogDur, cd[cd.Is_Weekend == 0].LogDur)
rows.append(("Mann-Whitney: log duration, weekend vs weekday creation", f"U = {U:,.0f}", p,
             f"rank-biserial r = {1 - 2*U/(len(cd[cd.Is_Weekend==1])*len(cd[cd.Is_Weekend==0])):.3f}"))
rho, p = stats.spearmanr(cd.Report_Hour, cd.LogDur); rows.append(("Spearman: log duration vs hour of creation", f"rho = {rho:.3f}", p, ""))
rho, p = stats.spearmanr(cd.Day_Of_Month, cd.LogDur); rows.append(("Spearman: log duration vs day of month", f"rho = {rho:.3f}", p, ""))
for c in ["Category_Name", "Department_Code", "Borough_Name", "Hour_Band", "Day_Name", "Is_Weekend"]:
    sub = cd[cd.Borough_Name != "Unspecified"] if c == "Borough_Name" else cd
    chi2, p, dof, _ = stats.chi2_contingency(pd.crosstab(sub[c], sub.Delayed_7d), correction=False)
    rows.append((f"Chi-square: delayed (>7 d) vs {c}", f"chi2 = {chi2:,.0f} (df {dof})", p, f"Cramer's V = {cramers_v(sub[c], sub.Delayed_7d):.3f}"))
sub = cd.dropna(subset=["Is_Recurring"])
chi2, p, dof, _ = stats.chi2_contingency(pd.crosstab(sub.Is_Recurring, sub.Delayed_7d), correction=False)
rows.append(("Chi-square: delayed (>7 d) vs recurring", f"chi2 = {chi2:,.1f} (df {dof})", p, f"Cramer's V = {cramers_v(sub.Is_Recurring, sub.Delayed_7d):.3f}"))
chi2, p, dof, _ = stats.chi2_contingency(pd.crosstab(df.Category_Name, df.Borough_Name), correction=False)
rows.append(("Chi-square: category vs borough (mix differs by borough?)", f"chi2 = {chi2:,.0f} (df {dof})", p, f"Cramer's V = {cramers_v(df.Category_Name, df.Borough_Name):.3f}"))
tests = pd.DataFrame(rows, columns=["Test", "Statistic", "p_value", "Effect size"])
tests["p_value"] = tests.p_value.map(lambda v: "< 1e-300" if v < 1e-300 else f"{v:.2e}")
print(tests.to_string(index=False))
tests.to_csv(OUT / "statistical_tests.csv", index=False)

# %% 12. Association with the delay label (Cramer's V, ranked) -> guides feature choice for mining
assoc = {c: cramers_v(cd[c], cd.Delayed_7d) for c in ["Category_Name", "Complaint_Type", "Descriptor", "Department_Code",
                                                         "Borough_Name", "Incident_Zip", "Hour_Band", "Day_Name"]}
assoc = pd.Series(assoc).sort_values()
fig, ax = plt.subplots(figsize=(7, 4)); sns.barplot(x=assoc.values, y=assoc.index, color=PALETTE[0], ax=ax)
ax.set_title("Association with 'delayed > 7 days' (Cramer's V)"); ax.set_ylabel("")
for i, v in enumerate(assoc.values): ax.text(v, i, f" {v:.2f}", va="center", fontsize=8)
save_fig("09_association_with_delay")
print(assoc.sort_values(ascending=False).round(3))
print("\nNote: Complaint_Type, Descriptor and ZIP have many levels, which inflates Cramer's V (small groups); read the rank, not the value.")

# %% 13. Clean feature table for Stage 5 (data mining)
f = df.copy()
f["Hour_Band"] = pd.cut(f.Report_Hour, [-1, 5, 11, 17, 23], labels=["Night_00_05", "Morning_06_11", "Afternoon_12_17", "Evening_18_23"]).astype(str)
f["Weekday_Num"] = f.Reported_Time.dt.dayofweek
f["Location_Known"] = f.Latitude.notna().astype(int)
f["Is_Closed"] = f.Is_Resolved.astype(int)
f["Duration_Hours"] = f.Resolution_Duration_Hours
f["Delayed_7d"] = np.where(f.Duration_Hours.notna(), (f.Duration_Hours > DELAY_HOURS).astype(float), np.nan)
f["Log_Duration"] = np.log1p(f.Duration_Hours)
f["Closed_Same_Minute"] = np.where(f.Duration_Hours.notna(), (f.Duration_Hours == 0).astype(float), np.nan)
cols = ["Report_ID", "Category_Code", "Category_Name", "Category_Group", "Complaint_Type", "Descriptor", "Department_Code",
        "Borough_Name", "Incident_Zip", "Grid_Cell_ID", "Latitude", "Longitude", "Location_Known", "Report_Hour", "Hour_Band",
        "Weekday_Num", "Day_Name", "Is_Weekend", "Day_Of_Month", "Is_Recurring", "Status_Name", "Is_Closed",
        "Duration_Hours", "Log_Duration", "Delayed_7d", "Closed_Same_Minute"]
f = f[cols]
f.to_csv(MINING / "mining_features.csv", index=False)
print(f"Feature table: {f.shape[0]:,} rows x {f.shape[1]} columns -> data/mining/mining_features.csv")
print(f"Labelled for delay (Closed with duration): {f.Delayed_7d.notna().sum():,}   delayed: {int(f.Delayed_7d.sum()):,} ({100*f.Delayed_7d.mean():.1f}%)")
print(f"With coordinates: {int(f.Location_Known.sum()):,}   recurrence known: {f.Is_Recurring.notna().sum():,}")
print(f.isna().sum()[lambda s: s > 0])
