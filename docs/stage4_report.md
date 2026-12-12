# FIXORA: Smart Urban Problem Reporting & Analysis

*Business Intelligence & Data Mining (BIDM) Project · Stage 4 Report: Data Analysis Using Python · 4th Year MIS*

Tags: **[Verified]** = produced by `analysis/stage4_eda.py`; **[Interpretation]** = our reading of the numbers, not proven.
Code: `analysis/stage4_eda.py` (reads the star schema in `database/fixora_dw.sqlite`, asserts that it matches the cleaned CSV, 35,164 rows). Console output: `reports/stage4/eda_console_output.txt`. Figures: `figures/stage4/`. Tables: `reports/stage4/`. Output for Stage 5: `data/mining/mining_features.csv`.

---

## 4.1 Dataset overview

| Item | Value |
|---|---|
| Requests (rows) | 35,164 (1 to 31 January 2025) |
| Closed (with a duration) | 34,366 (97.7%) |
| Not closed | 798 (2.3%): In Progress 331, Assigned 208, Pending 183, Open 42, Started 33, Unspecified 1 |
| Missing coordinates | 2,034 (5.8%), so also no recurrence flag |
| Other missing values | none; resolution time is missing only for the 798 not closed |

## 4.2 Univariate findings

![requests](../figures/stage4/01_requests_by_category_borough_agency.png)

- **Category:** Waste & Sanitation 30.1%, Water/Sewer/Drainage 23.2%, Street/Road 16.4%, Traffic Signals & Signs 15.3%, Sidewalk/Curb 7.7%, Street Light 7.4%.
- **Borough:** Brooklyn 11,723, Queens 10,555, Manhattan 5,038, Bronx 4,665, Staten Island 3,140.
- **Agency:** DOT 15,830, DSNY 10,618, DEP 8,156, DPR 560.
- **Top complaint types:** Water System 6,582, Street Condition 5,474, Traffic Signal Condition 4,383, Dirty Condition 3,994. **Top descriptors:** Trash 4,615, Pothole 3,704, Removal Request 2,296.

![time](../figures/stage4/02_time_patterns.png)

- **Weekly pattern:** about 800 requests per day on Saturday/Sunday against 1,150 to 1,390 on weekdays; Thursday is the highest day (1,389 average).
- **Hourly pattern:** 72.5% of requests are created between 07:00 and 16:59; peak at 14:00 (3,033). Daily volume ranges from 625 to 1,536 (mean 1,134).

## 4.3 Resolution time

![distribution](../figures/stage4/03_resolution_time_distribution.png)

| Statistic (closed requests, hours) | Value |
|---|---|
| Median | 26.8 (1.1 days) |
| Mean | 188.7 (7.9 days) |
| 90th / 95th / 99th percentile | 239 / 675 / 3,146 |
| Maximum | 16,377 (682 days) |
| Skewness | 10.9 |

The distribution is extremely right-skewed: the **mean (7.9 days) is 7 times the median (1.1 days)**. For this reason medians and log scale are used from here on; the K5 mean of Stage 1 is heavily influenced by a small number of very long cases (1,665 closed requests took more than 30 days, 588 more than 90 days). On a log scale the distribution is close to bell-shaped. 14.8% of closed requests (5,088) took longer than 7 days.

**Data quality finding [Verified]: 1,072 closed requests (3.1%) have a resolution time of exactly 0 hours**, i.e. the closed date equals the created date to the minute. They concentrate in DEP (9.4% of DEP's closed requests; mostly Water System, 719), and DOT (2.1%; Traffic Signal, Street Condition/pothole, Street Light). DSNY and DPR have none. The source does not say why. **[Interpretation]** these may be requests that the agency creates and closes itself or immediately; we keep them (they are in the KPI definitions) and tested in Stage 5 that removing them does not change the model quality.

## 4.4 Resolution time by category, agency and borough

![by group](../figures/stage4/04_resolution_by_category_agency_borough.png)

| Category | Closed | Median days | Mean days | 90th pct days | % over 7 days |
|---|---|---|---|---|---|
| Sidewalk / Curb Condition | 2,658 | 7.15 | 22.23 | 57.19 | **51.8** |
| Street Light Condition | 2,323 | 5.96 | 36.12 | 96.48 | **43.1** |
| Waste & Sanitation | 10,490 | 1.56 | 2.81 | 6.08 | 7.7 |
| Street / Road | 5,666 | 1.01 | 2.70 | 3.72 | 3.7 |
| Traffic Signals & Signs | 5,348 | 0.22 | 7.37 | 8.00 | 11.6 |
| Water, Sewer & Drainage | 7,881 | 0.12 | 5.46 | 11.03 | 13.6 |

| Agency | Closed | Median days | % over 7 days |
|---|---|---|---|
| DPR | 507 | 41.97 | **95.1** |
| DSNY | 10,533 | 1.58 | 7.8 |
| DOT | 15,445 | 1.16 | 17.6 |
| DEP | 7,881 | 0.12 | 13.6 |

- **Two categories explain most of the slowness:** Sidewalk/Curb and Street Light. In DOT's case the median is fast (1.2 days) but the mean (10.9 days) is pulled up by sidewalk and light cases.
- **DPR** has few requests (560) but nearly all take over 7 days (median 42 days). **[Verified]** all DPR requests are one complaint type, *Root/Sewer/Sidewalk Condition* (557 of 560 have the descriptor *Trees and Sidewalks Program*), and it sits inside the Sidewalk/Curb category. **This explains much of the Sidewalk result:** DOT sidewalk and curb requests are delayed 41.6% of the time (median 6.1 days, n = 2,151), DPR ones 95.1% (n = 507). DPR is 19% of closed Sidewalk requests but 35% of Sidewalk delays.
- **Borough:** differences are small (median 0.9 to 1.2 days; % over 7 days from 10.2% in Manhattan to 16.4% in the Bronx).

![heatmaps](../figures/stage4/05_category_borough_heatmaps.png)

Category x Borough: note that DPR (95% delayed) makes up 43% of the closed Sidewalk requests in Staten Island (69 of 162) against 1% in Manhattan, so part of the Staten Island and Brooklyn Sidewalk values is a DPR program effect, not a borough effect. The largest effects are **Street Light in Staten Island (85% over 7 days, n = 196)**, **Sidewalk in Staten Island (67%, n = 162)** and **Sidewalk/Street Light in Brooklyn (54% and 52%)**. Street/Road requests are fast everywhere (3% to 4% delayed), as is Waste in Queens (3%).

## 4.5 When the request is created

![time of creation](../figures/stage4/06_delay_by_time_of_creation.png)

Hour band (14.0% to 16.0% delayed), weekday (13.5% on Sunday to 17.3% on Monday) and day of month show only small differences. The statistical tests below confirm that these effects are very small.

## 4.6 Open requests and recurrence

![open and recurring](../figures/stage4/07_open_and_recurring.png)

- **Still open:** Street Light has by far the highest share (10.2%), then Water/Sewer 3.4%, Sidewalk 1.9%. By borough the Bronx is highest (4.4%) against 1.8% to 2.1% elsewhere. Remember that the file does not state its export date, so "open" may be closed later.
- **Recurring rate** (same category at the same ~100 m grid cell, closed in the previous 30 days; 33,130 requests with known location): overall **24.5%**. By category: Water/Sewer 36.1%, Traffic Signals 27.3%, Waste 24.1%, Street/Road 17.1%, Street Light 12.5%, Sidewalk 8.5%. By borough: Manhattan 28.7%, Brooklyn 24.9%, Staten Island 18.9%. **[Interpretation]** the rate reflects both repeat problems and the fast, frequent closing of some categories (a request can only be "recurring" if a previous one was *closed*), so it is high for fast categories and low for slow ones; it is not a pure measure of repeat failures.

## 4.7 Spatial patterns

![spatial](../figures/stage4/08_spatial.png)

33,130 requests have coordinates, in 17,287 grid cells. The median cell has **1** request; only 1,054 cells have 5 or more; the busiest cell has 62 requests (40.680, -73.965, Brooklyn). The busiest ZIP codes are 11220 (644), 11207 (563) and 10314 Staten Island (528). Demand is spread widely, with a small number of concentrated points; Stage 5 uses clustering to identify them.

## 4.8 Statistical tests

n is large (34,366), so almost every p-value is tiny. The **effect size** shows whether a difference matters. (epsilon^2 and Cramer's V: about 0.01 small, 0.06 to 0.1 medium, above 0.14 to 0.3 large.)

| Question | Test | Effect size | Reading |
|---|---|---|---|
| Duration differs by complaint type | Kruskal-Wallis | epsilon^2 = 0.354 | **Large** |
| ... by category | Kruskal-Wallis | epsilon^2 = 0.244 | **Large** |
| ... by agency | Kruskal-Wallis | epsilon^2 = 0.126 | Medium |
| ... by borough | Kruskal-Wallis | epsilon^2 = 0.002 | Negligible |
| ... by hour band / weekday | Kruskal-Wallis | epsilon^2 = 0.005 each | Negligible |
| Weekend vs weekday creation | Mann-Whitney | r = -0.064 | Negligible (weekend slightly faster) |
| Duration vs hour of creation | Spearman | rho = -0.007 (p = 0.23) | None |
| Duration vs day of month | Spearman | rho = -0.046 | Negligible |
| Delayed (>7 days) vs category | Chi-square | Cramer's V = 0.396 | **Large** |
| ... vs agency | Chi-square | V = 0.300 | **Large** |
| ... vs recurring | Chi-square | V = 0.142 | Small to medium |
| ... vs borough | Chi-square | V = 0.056 | Small |
| ... vs hour band / weekday / weekend | Chi-square | V = 0.028 / 0.033 / 0.013 | Negligible |
| Category mix differs by borough | Chi-square | V = 0.084 | Small |

Full list: `reports/stage4/statistical_tests.csv`.

![association](../figures/stage4/09_association_with_delay.png)

**Main conclusion:** *what* is reported (descriptor, complaint type, category, agency) determines how long it takes; *where* (borough) and *when* (hour, weekday) are almost irrelevant on their own. Stage 5 confirms this with a predictive model.

## 4.9 Feature table for Stage 5

`data/mining/mining_features.csv`: 35,164 rows x 26 columns. It holds the categorical attributes, hour band, weekday, weekend flag, day of month, coordinates and a location-known flag, the recurrence flag, and the targets: `Is_Closed`, `Duration_Hours`, `Log_Duration` (log(1 + hours)), `Delayed_7d` (1 if over 168 hours; 34,366 labelled, 5,088 positive = 14.8%) and `Closed_Same_Minute`. Missing values: coordinates and recurrence (2,034), duration and delay label (798, not closed). No rows were removed or imputed; imputation (median for coordinates) happens inside the model pipelines.

## 4.10 Summary and limits

1. Demand is dominated by sanitation and water problems; resolution time is dominated by sidewalk and street-light problems.
2. The median request closes in about a day, but a long tail (14.8% over 7 days; 588 over 90 days) pushes the mean to 7.9 days. Report medians and percentages, not only the K5 mean.
3. Borough differences are small once the type of problem is considered; Staten Island street lights and sidewalks, and Brooklyn sidewalks and lights, are the notable exceptions.
4. Limits: one month of one city; "closed" does not mean repaired; same-minute closures (1,072) may be administrative; the recurring rate depends on closing speed; results do not show causes.
