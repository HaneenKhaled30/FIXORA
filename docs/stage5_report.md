# FIXORA: Smart Urban Problem Reporting & Analysis

*Business Intelligence & Data Mining (BIDM) Project · Stage 5 Report: Data Mining · 4th Year MIS*

Tags: **[Verified]** = produced by `mining/stage5_mining.py` (fixed random seed 42, so results repeat); **[Interpretation]** = our reading. Console output: `reports/stage5/mining_console_output.txt`; tables: `reports/stage5/`; figures: `figures/stage5/`. Input: `data/mining/mining_features.csv` (Stage 4).

---

## 5.1 Choice of techniques and justification

| Technique | Business question (Stage 1 objective) | Used? | Why |
|---|---|---|---|
| **Classification** | Which requests will take more than 7 days to close? (AO-4, BO-5) | **Yes** | 34,366 labelled requests, a clear binary target (14.8% delayed), and features known at creation time. Lets managers flag at-risk requests early. |
| **Clustering** | Where are the hot spots, and which areas look alike? (AO-1, AO-5, BO-2, BO-6) | **Yes** (DBSCAN on location; K-means on ZIP profiles) | 33,130 requests have coordinates; no labels are needed. DBSCAN finds dense places of any shape and leaves isolated requests as noise; K-means segments ZIP codes for planning. |
| **Association rules** | Which combinations of category, agency, borough and time go with delay or recurrence? (AO-4, AO-5) | **Yes** (exploratory) | All fields are categorical, so transactions are natural. Output is easy to read for managers. |
| Text mining | n/a | **No** | The only text is the short `descriptor` (a controlled list of 273 values); there is no free-text description (see `data_sufficiency_report.md`). |

## 5.2 Classification: delayed (> 7 days) vs not delayed

**Target:** `Delayed_7d` (closed after more than 168 hours; the 7-day threshold is a team choice, not an agency target). **Population:** 34,366 closed requests (5,088 delayed). Requests still open are excluded because their final duration is unknown. **Features (all known when the request is created):** category, complaint type, descriptor (top 40, others grouped), agency, borough, hour band, weekday, hour, weekend flag, day of month, coordinates, recurrence flag. **No** status, closed date or duration is used, so there is no leakage from the outcome. **Split:** 75% train / 25% test, stratified (test = 8,592 requests); 5-fold cross-validation on the train part.

![classification](../figures/stage5/01_classification_evaluation.png)

| Model | CV ROC-AUC | Test ROC-AUC | Test PR-AUC | Precision | Recall | F1 |
|---|---|---|---|---|---|---|
| Baseline (always "not delayed") | 0.500 | 0.500 | 0.148 | 0 | 0 | 0 |
| Logistic regression | 0.853 | 0.851 | 0.559 | 0.347 | 0.770 | 0.479 |
| Decision tree (depth 6) | 0.811 | 0.810 | 0.496 | 0.258 | 0.876 | 0.398 |
| Random forest | 0.893 | 0.893 | 0.659 | 0.454 | 0.790 | 0.577 |
| **Gradient boosting** | **0.896** | **0.895** | **0.673** | 0.792 | 0.416 | 0.545 |

Precision, recall and F1 use the default 0.5 threshold; ROC-AUC and PR-AUC do not depend on a threshold. Random and gradient-boosting models are close; the gradient boosting model is the best in both cross-validation and test.

**Why not accuracy:** the baseline that never predicts a delay already has 85.2% accuracy. PR-AUC is therefore the fairer measure: random guessing gives 0.148; gradient boosting reaches **0.673**.

**Reading the result [Verified]:**

- Gradient boosting separates delayed from not delayed well (ROC-AUC 0.895). At the 0.5 threshold it is precise but cautious: of 1,272 delayed test requests it finds 529 (recall 41.6%) with 139 false alarms (precision 79.2%). The random forest (class-weighted) makes the opposite trade: recall 79.0%, precision 45.4%. **The threshold is a business choice:** a manager who wants to catch most delays accepts more false alarms.
- **Feature importance** (drop in test ROC-AUC when a feature is shuffled; `reports/stage5/classification_permutation_importance.csv`): descriptor 0.107, complaint type 0.087, category 0.083, then day of month 0.024, borough 0.023, recurrence 0.015, longitude/latitude 0.015/0.013. Hour, weekend and agency are almost zero. ![importance](../figures/stage5/02_classification_feature_importance.png)
- **Robustness** (`classification_robustness.csv`, same gradient boosting setting):

| Feature set | Test ROC-AUC | PR-AUC |
|---|---|---|
| All features | 0.895 | 0.673 |
| Category + agency only | 0.752 | 0.398 |
| Category + agency + borough | 0.782 | 0.466 |
| Where/when only (no issue type) | 0.609 | 0.205 |
| All features, same-minute closures removed (n = 33,294) | 0.897 | 0.692 |

  **What kind of problem it is** carries most of the information; the detailed descriptor adds a lot beyond the category (0.752 to 0.895). **Where and when alone** are weak (0.609). Removing the 1,072 same-minute closures does not reduce quality.
- **Highest-risk segments** (category x borough, at least 100 closed; `delay_risk_segments.csv`): Street Light in Staten Island 85.2% delayed (n = 196), Sidewalk in Staten Island 66.7% (162), Sidewalk in Queens 54.3% (845), Sidewalk in Brooklyn 54.0% (1,021), Street Light in Brooklyn 52.1% (633).

**Limits:** the test set was used to compare the five models (the cross-validation ranking is the same); day of month and borough have some importance but with one month of data we cannot tell whether this is a real pattern or chance; the model predicts which requests are slow, it does not explain *why* (for example crew capacity is not in the data).

## 5.3 Clustering

### 5.3.1 Spatial hot spots (DBSCAN)

Parameters: radius 150 m (haversine distance), at least 25 requests, on the 33,130 located requests. These were chosen so that a hot spot is a place with at least 25 requests within a few city blocks; they are a **[Design]** choice and other values would give other results.

![dbscan](../figures/stage5/03_dbscan_hotspots.png)

- **68 hot spots** containing 3,060 requests (**9.2%** of located requests); the other 90.8% are isolated (noise). Demand is therefore mostly spread out, with a small number of concentrated places.
- Hot spots by main category: Water/Sewer/Drainage 34, Waste & Sanitation 22, Traffic Signals 5, Street/Road 4, Street Light 3. By borough: Queens 24, Brooklyn 23, Manhattan 12, Bronx 7, Staten Island 2.
- Largest: a Brooklyn cluster near (40.65, -74.01) with **281 requests**, 64% water-related, 44% recurring; a Bronx cluster with 129 requests, 84% waste (mostly Illegal Dumping), 58% recurring; Manhattan clusters of "Dirty Condition" with 73% recurring (`spatial_hotspots_dbscan.csv`).
- Quality: silhouette 0.809 on a random sample of clustered points. This is optimistic, because noise points are not included and DBSCAN clusters are compact by construction; it only says the hot spots are clearly separated from each other.

**[Interpretation]** Hot spots are the candidates for root-cause inspection (BO-6). Water-related hot spots close within minutes to hours (median close to 0 days), so their value is in repeated problems, not delay.

### 5.3.2 ZIP-code segments (K-means)

165 ZIP codes with at least 50 requests, described by: volume (log), % delayed, median days, % recurring, % open and the share of each of the six categories (standardised). k from 2 to 8 was tested with the silhouette score.

| Segment | ZIPs | Avg requests | % delayed | % recurring | % open | Distinguishing feature |
|---|---|---|---|---|---|---|
| 0 | 17 | 171 | 19.5 | 16.7 | 5.2 | Highest street-light share (16.7%); slowest, most open; 8 of 17 are in the Bronx |
| 1 | 88 | 216 | 13.5 | 24.6 | 1.8 | Waste & Sanitation heavy (36.5%) |
| 2 | 60 | 202 | 14.7 | 24.5 | 2.0 | Water/Sewer heavy (31.9%); 31 of 60 in Queens |

**The structure is weak: best silhouette 0.132 (k = 3; k = 2 to 8 all lie between 0.117 and 0.132).** ZIP codes do not form clearly separated groups; the segments are a convenient description of the *mix* (street-light-heavy ZIPs perform worse), not natural classes. We do not recommend using them for anything beyond a first screening. Members: `zip_segments_members.csv`.

## 5.4 Association rules

Method: Apriori (own implementation with numpy, no extra library), minimum support 1%, itemsets up to 3 items, items = category, agency, borough, hour band, weekday/weekend, recurrence, and outcome (delayed, closed within 7 days, still open). We keep rules whose consequent is **Delayed > 7 days**, **Recurring** or **Still open**, with lift at least 1.5 and confidence at least 30%. Equivalent rules (same support and confidence, such as agency DEP = category Water) are shown once. 22 strong rules remain (`association_rules_strong.csv`). Base rates are measured on all 35,164 requests.

| Rule | Support | Confidence | Lift |
|---|---|---|---|
| Agency = DPR, weekday => Delayed > 7 days | 1.2% (436) | 86.9% | 6.0 |
| Agency = DPR => Delayed > 7 days | 1.4% (482) | 86.1% | 5.9 |
| Sidewalk / Curb, Queens => Delayed | 1.3% (459) | 54.2% | 3.7 |
| Sidewalk / Curb, Brooklyn => Delayed | 1.6% (551) | 53.2% | 3.7 |
| Sidewalk / Curb => Delayed | 3.9% (1,377) | 50.8% | 3.5 |
| Agency = DEP, Queens => Recurring | 3.2% (1,111) | 38.4% | 1.7 |
| Agency = DEP, Brooklyn => Recurring | 2.9% (1,034) | 38.0% | 1.6 |
| Agency = DEP => Recurring | 8.3% (2,906) | 35.6% | 1.5 |

Base rates: delayed 14.5%, recurring 23.0%. **No strong rule exists for "still open"** at 1% support: the group with the highest open share (Street Light, 10.2% open) contributes only about 264 open requests, or 0.75% of all requests, which is below the 1% support limit.

**DPR rule:** the DPR rules are one complaint type (*Root/Sewer/Sidewalk Condition*, the "Trees and Sidewalks Program"), so they restate a single program, not an agency-wide pattern. The Sidewalk rules are also partly this effect: DOT sidewalk/curb requests alone are delayed 41.6%, DPR 95.1%.

**Honest reading:** the rules mostly repeat what OLAP and EDA already show. The longer rules (with borough, weekday or hour) have almost the same lift as the single item (for example DEP alone 1.5; DEP + weekday 1.5), so borough and time add little. The technique is useful for presenting simple "if-then" statements to managers; it is not a source of new findings here.

## 5.5 Summary of mining findings

1. **Delay is predictable from the type of problem** (ROC-AUC 0.895, PR-AUC 0.673 against 0.148 for chance). Descriptor, complaint type and category carry the signal; borough and time carry little.
2. **Sidewalk/Curb and Street Light requests** are the high-risk groups (43% to 52% delayed). Inside Sidewalk/Curb, the DPR *Trees and Sidewalks Program* requests (n = 507) are delayed 95% of the time; DOT sidewalk/curb requests 42%.
3. **Demand hot spots are few** (68 places, 9.2% of located requests), concentrated in water and sanitation, and often recurring.
4. ZIP-code segmentation and association rules give limited extra value on one month of data.

## 5.6 Limitations

- One month, one city: no seasonality, no way to test the models on a later period (a time-based validation is the next step when more months are loaded).
- "Delayed" depends on the team's 7-day threshold; closed is not the same as repaired.
- 798 requests that were not closed are outside the classification; the model describes requests that were eventually closed.
- 5.8% of requests have no coordinates and are excluded from clustering and recurrence.
- Model scores are descriptive and must not be used to rank agencies or staff: crew size, request complexity and agency rules are not in the data.

## 5.7 Files of this stage

| File | Content |
|---|---|
| `mining/stage5_mining.py` | Classification, clustering and association rules, writes all tables and figures |
| `analysis/build_notebooks.py` | Builds `notebooks/stage4_eda.ipynb` and `notebooks/stage5_mining.ipynb` with executed outputs |
| `reports/stage5/*.csv`, `decision_tree_rules_depth3.txt` | Model comparison, importance, robustness, risk segments, hot spots, ZIP segments, rules |
| `figures/stage5/` | 5 figures |
