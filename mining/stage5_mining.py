# %% [markdown]
# # FIXORA Stage 5: Data Mining (Classification, Clustering, Association Rules)
# Input: `data/mining/mining_features.csv` (written by `analysis/stage4_eda.py`). Run from the project root:
# `python mining/stage5_mining.py`. Text mining is not applicable (see docs/stage5_report.md).

# %% Setup
import itertools
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.cluster import DBSCAN, KMeans
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, confusion_matrix, f1_score, precision_score,
                             recall_score, roc_auc_score, roc_curve, precision_recall_curve, silhouette_score)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier, export_text

warnings.filterwarnings("ignore")
ROOT = Path.cwd()
if not (ROOT / "data").exists() and "__file__" in globals():
    ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "figures" / "stage5"
OUT = ROOT / "reports" / "stage5"
for p in (FIG, OUT):
    p.mkdir(parents=True, exist_ok=True)
SEED = 42
sns.set_theme(style="whitegrid", context="notebook")
PALETTE = sns.color_palette("deep")
_SAVED = []


def save_fig(name):
    path = FIG / f"{name}.png"
    plt.tight_layout(); plt.savefig(path, dpi=130); _SAVED.append(path); plt.close("all")


df = pd.read_csv(ROOT / "data" / "mining" / "mining_features.csv")
print(f"Feature table: {df.shape[0]:,} rows x {df.shape[1]} columns")

# %% PART A. CLASSIFICATION: will a request take more than 7 days to close?
# Target: Delayed_7d (1 = closed after more than 168 h). Population: the 34,366 Closed requests.
# Only information known when the request is created is used as a feature (no status, no closed time).
lab = df[df.Delayed_7d.notna()].copy()
top_desc = lab.Descriptor.value_counts().head(40).index
lab["Descriptor_Top"] = np.where(lab.Descriptor.isin(top_desc), lab.Descriptor, "Other")
lab["Is_Recurring_Cat"] = lab.Is_Recurring.map({0.0: "No", 1.0: "Yes"}).fillna("Unknown")
CAT = ["Category_Code", "Complaint_Type", "Descriptor_Top", "Department_Code", "Borough_Name", "Hour_Band", "Day_Name", "Is_Recurring_Cat"]
NUM = ["Report_Hour", "Is_Weekend", "Day_Of_Month", "Latitude", "Longitude"]
y = lab.Delayed_7d.astype(int)
print(f"Labelled: {len(lab):,}   delayed: {y.sum():,} ({100*y.mean():.1f}%)   -> imbalanced, so accuracy alone is misleading")
Xtr, Xte, ytr, yte = train_test_split(lab[CAT + NUM], y, test_size=.25, stratify=y, random_state=SEED)
print(f"Train {len(Xtr):,}   Test {len(Xte):,}")


def prep(scale):
    num = [("imp", SimpleImputer(strategy="median"))] + ([("sc", StandardScaler())] if scale else [])
    return ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore", min_frequency=5, sparse_output=False), CAT),
                              ("num", Pipeline(num), NUM)])


models = {
    "Baseline (always 'not delayed')": Pipeline([("p", prep(False)), ("m", DummyClassifier(strategy="prior"))]),
    "Logistic regression": Pipeline([("p", prep(True)), ("m", LogisticRegression(max_iter=2000, class_weight="balanced", C=1.0))]),
    "Decision tree (depth 6)": Pipeline([("p", prep(False)), ("m", DecisionTreeClassifier(max_depth=6, min_samples_leaf=50, class_weight="balanced", random_state=SEED))]),
    "Random forest": Pipeline([("p", prep(False)), ("m", RandomForestClassifier(n_estimators=250, min_samples_leaf=5, class_weight="balanced", n_jobs=-1, random_state=SEED))]),
    "Gradient boosting": Pipeline([("p", prep(False)), ("m", HistGradientBoostingClassifier(max_iter=200, learning_rate=.08, random_state=SEED))]),
}
skf = StratifiedKFold(5, shuffle=True, random_state=SEED)
rows, fitted, proba = [], {}, {}
for name, mdl in models.items():
    cv_auc = cross_val_score(mdl, Xtr, ytr, cv=skf, scoring="roc_auc", n_jobs=1)
    mdl.fit(Xtr, ytr); fitted[name] = mdl
    p = mdl.predict_proba(Xte)[:, 1]; proba[name] = p
    pred = (p >= .5).astype(int) if "Baseline" not in name else np.zeros(len(yte), int)
    rows.append({"Model": name, "CV ROC-AUC (train, 5-fold)": f"{cv_auc.mean():.3f} +/- {cv_auc.std():.3f}",
                 "Test ROC-AUC": roc_auc_score(yte, p), "Test PR-AUC": average_precision_score(yte, p),
                 "Precision": precision_score(yte, pred, zero_division=0), "Recall": recall_score(yte, pred),
                 "F1": f1_score(yte, pred), "Accuracy": (pred == yte).mean()})
res = pd.DataFrame(rows)
print(res.round(3).to_string(index=False))
res.round(4).to_csv(OUT / "classification_model_comparison.csv", index=False)
print(f"\nPR-AUC of a random classifier = prevalence = {yte.mean():.3f}")

# %% A2. Best model: curves, confusion matrix, feature importance
best = res.iloc[1:].sort_values("Test ROC-AUC", ascending=False).iloc[0].Model
print("Best model by test ROC-AUC:", best)
fig, ax = plt.subplots(1, 3, figsize=(17, 4.8))
for name in list(models)[1:]:
    fpr, tpr, _ = roc_curve(yte, proba[name]); ax[0].plot(fpr, tpr, label=f"{name} ({roc_auc_score(yte, proba[name]):.3f})")
    pr, rc, _ = precision_recall_curve(yte, proba[name]); ax[1].plot(rc, pr, label=name)
ax[0].plot([0, 1], [0, 1], "k--", lw=1); ax[0].set_title("ROC curve (test set)"); ax[0].set_xlabel("false positive rate"); ax[0].set_ylabel("true positive rate"); ax[0].legend(fontsize=7)
ax[1].axhline(yte.mean(), color="k", ls="--", lw=1); ax[1].set_title("Precision-recall curve (dashed = random)"); ax[1].set_xlabel("recall"); ax[1].set_ylabel("precision")
cm = confusion_matrix(yte, (proba[best] >= .5).astype(int))
sns.heatmap(cm, annot=True, fmt=",d", cmap="Blues", cbar=False, ax=ax[2], xticklabels=["not delayed", "delayed"], yticklabels=["not delayed", "delayed"])
ax[2].set_title(f"Confusion matrix: {best}"); ax[2].set_xlabel("predicted"); ax[2].set_ylabel("actual")
save_fig("01_classification_evaluation")
tn, fp, fn, tp = cm.ravel(); print(f"Confusion matrix ({best}): TN={tn:,} FP={fp:,} FN={fn:,} TP={tp:,}")

# permutation importance on original columns (test set, ROC-AUC drop)
imp = permutation_importance(fitted[best], Xte, yte, scoring="roc_auc", n_repeats=5, random_state=SEED, n_jobs=1)
imp = pd.Series(imp.importances_mean, index=Xte.columns).sort_values(ascending=False)
print("\nPermutation importance (drop in test ROC-AUC):\n", imp.round(4))
imp.round(4).to_csv(OUT / "classification_permutation_importance.csv", header=["auc_drop"])
fig, ax = plt.subplots(figsize=(7, 4.8)); sns.barplot(x=imp.values, y=imp.index, color=PALETTE[0], ax=ax)
ax.set_title(f"Feature importance ({best})\ndrop in test ROC-AUC when shuffled"); ax.set_ylabel("")
save_fig("02_classification_feature_importance")

# %% A3. Robustness: what if the score only uses a coarse view, and what if same-minute closures are removed?
def fit_eval(cols_cat, cols_num, data, label):
    ct = ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore", min_frequency=5, sparse_output=False), cols_cat),
                            ("num", Pipeline([("imp", SimpleImputer(strategy="median"))]), cols_num)])
    mdl = Pipeline([("p", ct), ("m", HistGradientBoostingClassifier(max_iter=200, learning_rate=.08, random_state=SEED))])
    yy = data.Delayed_7d.astype(int)
    a, b, c, d = train_test_split(data[cols_cat + cols_num], yy, test_size=.25, stratify=yy, random_state=SEED)
    mdl.fit(a, c); p = mdl.predict_proba(b)[:, 1]
    return {"Setting": label, "n": len(data), "Test ROC-AUC": roc_auc_score(d, p), "Test PR-AUC": average_precision_score(d, p)}


rob = [fit_eval(CAT, NUM, lab, "All features (reference)"),
       fit_eval(["Category_Code", "Department_Code"], [], lab, "Category + agency only"),
       fit_eval(["Category_Code", "Department_Code", "Borough_Name"], [], lab, "Category + agency + borough"),
       fit_eval(["Borough_Name", "Hour_Band", "Day_Name"], ["Report_Hour", "Is_Weekend", "Day_Of_Month"], lab, "Where/when only (no issue type)"),
       fit_eval(CAT, NUM, lab[lab.Closed_Same_Minute == 0], "All features, same-minute closures removed")]
rob = pd.DataFrame(rob); print(rob.round(3).to_string(index=False)); rob.round(4).to_csv(OUT / "classification_robustness.csv", index=False)

# %% A4. Interpretable view: a shallow decision tree and per-segment delay rates
tree_pipe = Pipeline([("p", prep(False)), ("m", DecisionTreeClassifier(max_depth=3, min_samples_leaf=100, random_state=SEED))]).fit(Xtr, ytr)
names = tree_pipe.named_steps["p"].get_feature_names_out()
txt = export_text(tree_pipe.named_steps["m"], feature_names=list(names), max_depth=3)
print(txt); (OUT / "decision_tree_rules_depth3.txt").write_text(txt, encoding="utf-8")
seg = lab.groupby(["Category_Name", "Borough_Name"]).Delayed_7d.agg(["size", "mean"])
seg = seg[(seg["size"] >= 100) & (seg.index.get_level_values(1) != "Unspecified")].sort_values("mean", ascending=False)
seg["mean"] = (100 * seg["mean"]).round(1); seg.columns = ["closed_n", "pct_delayed"]
print("\nHighest-risk segments (>= 100 closed):\n", seg.head(8)); seg.to_csv(OUT / "delay_risk_segments.csv")

# %% PART B1. CLUSTERING: spatial hot spots with DBSCAN (requests with coordinates)
geo = df[df.Location_Known == 1].copy()
R = 6371000.0
coords = np.radians(geo[["Latitude", "Longitude"]].values)
EPS_M, MIN_S = 150, 25
db = DBSCAN(eps=EPS_M / R, min_samples=MIN_S, metric="haversine", algorithm="ball_tree").fit(coords)
geo["Cluster"] = db.labels_
nc = geo.Cluster.max() + 1
print(f"DBSCAN (eps = {EPS_M} m, min_samples = {MIN_S}): {nc} hot spots, {100*(geo.Cluster>=0).mean():.1f}% of located requests inside a hot spot, noise {100*(geo.Cluster<0).mean():.1f}%")
in_c = geo[geo.Cluster >= 0]
smp = in_c.sample(min(8000, len(in_c)), random_state=SEED)
sil = silhouette_score(np.radians(smp[["Latitude", "Longitude"]].values), smp.Cluster.values, metric="haversine") if nc > 1 else float("nan")
print(f"Silhouette (random sample of {len(smp):,} clustered points, haversine; noise excluded, so optimistic): {sil:.3f}")


def top(s):
    return s.value_counts().index[0]


hs = in_c.groupby("Cluster").agg(requests=("Report_ID", "size"), lat=("Latitude", "mean"), lon=("Longitude", "mean"),
                                  borough=("Borough_Name", top), main_category=("Category_Name", top),
                                  main_complaint=("Complaint_Type", top), pct_recurring=("Is_Recurring", lambda s: 100 * s.mean()),
                                  median_days=("Duration_Hours", lambda s: s.median() / 24)).sort_values("requests", ascending=False)
hs["main_category_share_pct"] = in_c.groupby("Cluster").Category_Name.agg(lambda s: 100 * s.value_counts(normalize=True).iloc[0])
hs = hs.round(2); hs.to_csv(OUT / "spatial_hotspots_dbscan.csv"); print(hs.head(10).to_string())
fig, ax = plt.subplots(figsize=(8.5, 8))
ax.scatter(geo[geo.Cluster < 0].Longitude, geo[geo.Cluster < 0].Latitude, s=1, color="#cccccc", label="noise")
sc = ax.scatter(in_c.Longitude, in_c.Latitude, s=4, c=in_c.Cluster % 20, cmap="tab20", label="hot spot")
ax.set_aspect(1.3); ax.set_title(f"DBSCAN hot spots ({nc} clusters, eps {EPS_M} m, min {MIN_S} requests)")
save_fig("03_dbscan_hotspots")

# %% PART B2. CLUSTERING: segment ZIP codes by demand and performance profile (K-means)
z = df[df.Incident_Zip.astype(str).str.fullmatch(r"\d{5}")].copy()
g = z.groupby("Incident_Zip")
zp = pd.DataFrame({"requests": g.size(), "pct_delayed": 100 * g.Delayed_7d.mean(), "median_days": g.Duration_Hours.median() / 24,
                   "pct_recurring": 100 * g.Is_Recurring.mean(), "pct_open": 100 * (1 - g.Is_Closed.mean())})
mix = pd.crosstab(z.Incident_Zip, z.Category_Name, normalize="index") * 100
zp = zp.join(mix); zp = zp[zp.requests >= 50].dropna()
print(f"ZIP codes with >= 50 requests: {len(zp)} (of {z.Incident_Zip.nunique()})")
Xz = StandardScaler().fit_transform(np.log1p(zp[["requests"]]).join(zp.drop(columns="requests")))
ks = list(range(2, 9)); sils = []
for k in ks:
    sils.append(silhouette_score(Xz, KMeans(k, n_init=20, random_state=SEED).fit_predict(Xz)))
print("Silhouette by k:", {k: round(s, 3) for k, s in zip(ks, sils)})
K = ks[int(np.argmax(sils))]
km = KMeans(K, n_init=20, random_state=SEED).fit(Xz); zp["Segment"] = km.labels_
prof = zp.groupby("Segment").agg(zips=("requests", "size"), avg_requests=("requests", "mean"), pct_delayed=("pct_delayed", "mean"),
                                 median_days=("median_days", "mean"), pct_recurring=("pct_recurring", "mean"), pct_open=("pct_open", "mean"),
                                 **{c: (c, "mean") for c in mix.columns}).round(1)
print(f"Chosen k = {K} (best silhouette {max(sils):.3f})"); print(prof.T.to_string())
prof.to_csv(OUT / "zip_segments_profile.csv"); zp.round(2).to_csv(OUT / "zip_segments_members.csv")
zb = z.drop_duplicates("Incident_Zip").set_index("Incident_Zip").Borough_Name
print("\nBoroughs per segment:\n", pd.crosstab(zp.Segment, zb.reindex(zp.index)))
fig, ax = plt.subplots(1, 2, figsize=(13, 4.6))
ax[0].plot(ks, sils, marker="o"); ax[0].axvline(K, color="#c44e52", ls="--"); ax[0].set_title("K-means on ZIP profiles: silhouette by k"); ax[0].set_xlabel("k")
sns.scatterplot(data=zp, x="requests", y="pct_delayed", hue="Segment", palette="deep", ax=ax[1]); ax[1].set_xscale("log")
ax[1].set_title("ZIP codes: volume vs % delayed, by segment")
save_fig("04_zip_segments")

# %% PART C. ASSOCIATION RULES (Apriori implemented with numpy; no extra library needed)
t = df.copy()
t["Status"] = np.where(t.Delayed_7d == 1, "Delayed>7d", np.where(t.Delayed_7d == 0, "Closed<=7d", "StillOpen"))
t["Recurring"] = t.Is_Recurring.map({1.0: "Recurring", 0.0: "NotRecurring"})
t["DayType"] = np.where(t.Is_Weekend == 1, "Weekend", "Weekday")
t["Cat"] = t.Category_Name
t["Borough"] = t.Borough_Name.replace("Unspecified", np.nan)
t["Hour"] = t.Hour_Band
cols = ["Cat", "Borough", "Hour", "DayType", "Recurring", "Status", "Department_Code"]
B = pd.concat([pd.get_dummies(t[c], prefix=c, prefix_sep="=") for c in cols], axis=1).astype(bool)
N = len(B); MIN_SUP = 0.01
items = [c for c in B.columns if B[c].mean() >= MIN_SUP]
M = B[items].values; sup = {frozenset([i]): M[:, k].mean() for k, i in enumerate(items)}
levels = [dict((s, v) for s, v in sup.items())]
for size in (2, 3):
    nxt = {}
    prev = list(levels[-1])
    cand = {frozenset(a | b) for a, b in itertools.combinations(prev, 2) if len(a | b) == size}
    for cset in cand:
        if all(frozenset(sub) in levels[-1] for sub in itertools.combinations(cset, size - 1)):
            idx = [items.index(i) for i in cset]
            s = M[:, idx].all(axis=1).mean()
            if s >= MIN_SUP: nxt[cset] = s
    levels.append(nxt)
freq = {k: v for lvl in levels for k, v in lvl.items()}
print(f"Items: {len(items)}   frequent itemsets (support >= {MIN_SUP:.0%}): {len(freq)}")
rules = []
for iset, s in freq.items():
    if len(iset) < 2: continue
    for c in iset:
        a = iset - {c}
        conf = s / freq[a]; lift = conf / freq[frozenset([c])]
        rules.append((" & ".join(sorted(a)), c, s, conf, lift))
rules = pd.DataFrame(rules, columns=["antecedent", "consequent", "support", "confidence", "lift"])
rules = rules[rules.consequent.isin(["Status=Delayed>7d", "Recurring=Recurring", "Status=StillOpen"])]
rules = rules[~rules.apply(lambda r: r.consequent.split("=")[0] in r.antecedent, axis=1)]
# 'Status=' items describe the outcome, so they are not used as conditions for another outcome
rules = rules[~rules.antecedent.str.contains("Status=")]
strong = rules[(rules.lift >= 1.5) & (rules.confidence >= 0.3) & (rules.support >= 0.01)].sort_values(["consequent", "lift"], ascending=[True, False])
# rules with identical support and confidence are equivalent (e.g. Department DEP == Category Water): keep the shortest antecedent
strong = (strong.assign(_len=strong.antecedent.str.count("&"), _k=strong.support.round(6).astype(str) + "|" + strong.confidence.round(6).astype(str) + "|" + strong.consequent)
          .sort_values(["_len", "lift"], ascending=[True, False]).drop_duplicates("_k").drop(columns=["_len", "_k"])
          .sort_values(["consequent", "lift"], ascending=[True, False]))
strong["n_requests"] = (strong.support * N).round().astype(int)
print(f"Rules with consequent Delayed / Recurring / StillOpen: {len(rules)}   strong (lift >= 1.5, conf >= 0.3): {len(strong)}")
for cons, gdf in strong.groupby("consequent"):
    print(f"\n== {cons} (base rate among all {N:,} requests: {100*B[cons].mean():.1f}%) =="); print(gdf.head(8).round(3).to_string(index=False))
strong.round(4).to_csv(OUT / "association_rules_strong.csv", index=False)
rules.sort_values("lift", ascending=False).round(4).to_csv(OUT / "association_rules_all_target_rules.csv", index=False)
top_r = strong.sort_values("lift", ascending=False).head(12)
fig, ax = plt.subplots(figsize=(10, 5.2))
lbl = (top_r.antecedent.str.replace("Cat=", "") + "  ->  " + top_r.consequent).values[::-1]
ax.barh(range(len(top_r)), top_r.lift.values[::-1], color=PALETTE[0]); ax.set_yticks(range(len(top_r))); ax.set_yticklabels(lbl, fontsize=7)
ax.axvline(1, color="k", lw=1); ax.set_xlabel("lift"); ax.set_title("Top association rules by lift (support >= 1%, confidence >= 30%)")
save_fig("05_association_rules")
