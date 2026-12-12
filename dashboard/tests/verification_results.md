# FIXORA data layer - verification results

Run: 2026-12-10 13:00
Result: **74 of 74 checks passed**

## Environment of this run

| Component | Used in this run | Pinned for the dashboard (requirements.txt) |
|---|---|---|
| Python | 3.12.3 | 3.15.2 (reported by the user; not pinned in requirements) |
| pandas | 3.0.6 | 3.1.0 |
| numpy | 2.5.4 | 2.5.5 |
| streamlit | not installed | 1.67.0 |
| plotly | not installed | 7.2.0 |

The versions used in this run **differ** from the pinned pandas and NumPy versions. The checks below prove the data layer on the versions listed above only; they do not prove it on the pinned versions. Run this script again after installing the pinned requirements (`python dashboard\tests\verify_data_layer.py`); this file is then rewritten with the pinned versions.
(Streamlit and Plotly are not used by this script.)

## Checks

| # | Check | Result |
|---|---|---|
| 1 | All source files listed in the registry exist (except the Stage 7 report, not written yet) | PASS |
| 2 | K1 total = 35,164 (saved KPI results) | PASS |
| 3 | K2 open = 797 | PASS |
| 4 | K3 resolved = 34,366 | PASS |
| 5 | K4 resolution rate = 97.73 | PASS |
| 6 | K5 average resolution = 7.86 days | PASS |
| 7 | K8 recurring rate = 24.46 (33,130 known locations) | PASS |
| 8 | K9 resolved within 7 days = 85.19 | PASS |
| 9 | Not closed = 798 including 1 Unspecified (decision D20) | PASS |
| 10 | Median resolution time shows as 1.1 days (decision D8) | PASS |
| 11 | K6 has 6 categories, K7 has 6 boroughs, K10 has 4 agencies | PASS |
| 12 | K10 average days per agency equal the Stage 4 table | PASS |
| 13 | K6 average days per category equal the Stage 4 table | PASS |
| 14 | K7 issues per borough equal the saved OLAP roll-up | PASS |
| 15 | Delay among closed = 14.8% (5,088 / 34,366) | PASS |
| 16 | Delay among all requests = 14.5% (5,088 / 35,164) | PASS |
| 17 | Stage 5 association-rule base rate for delay equals 5,088 / 35,164 (saved values are rounded to 4 decimals) | PASS |
| 18 | Category shares equal the Stage 4 output (30.1, 23.2, 16.4, 15.3, 7.7, 7.4) | PASS |
| 19 | Short category names cover all 6 categories without collisions | PASS |
| 20 | Peak hour = 14:00 with 3,033 requests | PASS |
| 21 | 72.5% of requests created 07:00-16:59 | PASS |
| 22 | Weekday averages equal the Stage 4 output (Mon 1160.0 ... Sun 817.0) | PASS |
| 23 | Daily requests: min 625, mean 1134, max 1536 | PASS |
| 24 | Same-minute closures 1,072; under 1 hour 4,224; over 7 d 5,088; over 30 d 1,665; over 90 d 588 | PASS |
| 25 | Duration percentiles match Stage 4 (median 26.77 h, p90 239.26 h, p99 3145.77 h) | PASS |
| 26 | Duration bands add up to all closed requests | PASS |
| 27 | Recurring rate by category equals Stage 4 (36.1, 27.3, 24.1, 17.1, 12.5, 8.5) | PASS |
| 28 | Recurring rate by borough equals Stage 4 (28.7, 24.9, 23.9, 23.8, 18.9) | PASS |
| 29 | Overall recurrence 24.46% on 33,130 known locations | PASS |
| 30 | Still-open share by category equals Stage 4 (Street Light 10.20, Water 3.37, Sidewalk 1.92 ...) | PASS |
| 31 | Delay by hour band equals Stage 4 (night 14.0, morning 13.8, afternoon 16.0, evening 14.4) | PASS |
| 32 | Delay by weekday equals Stage 4 (Mon 17.3 ... Sun 13.5) | PASS |
| 33 | Same-minute closures by agency (DEP 9.4, DOT 2.1, DPR 0.0, DSNY 0.0) | PASS |
| 34 | 33,130 requests with coordinates, 5.8% missing | PASS |
| 35 | Stage 4 table resolution_by_category_name.csv reproduced exactly | PASS |
| 36 | Stage 4 table resolution_by_department_code.csv reproduced exactly | PASS |
| 37 | Stage 4 table resolution_by_borough_name.csv reproduced exactly | PASS |
| 38 | Stage 4 statistical tests file loads (17 tests) | PASS |
| 39 | Day filter 1-15: warehouse SQL equals feature-table recomputation | PASS |
| 40 | Day filter 10-31: warehouse SQL equals feature-table recomputation | PASS |
| 41 | Day filter 5-5: warehouse SQL equals feature-table recomputation | PASS |
| 42 | Day filter 20-28: warehouse SQL equals feature-table recomputation | PASS |
| 43 | Whole-month range returns the original validated values | PASS |
| 44 | Daily curve k1: 31 real daily points (each day has at least 30 records) | PASS |
| 45 | Daily curve k4: 31 real daily points (each day has at least 30 records) | PASS |
| 46 | Daily curve k5: 31 real daily points (each day has at least 30 records) | PASS |
| 47 | Daily curve k8: 31 real daily points (each day has at least 30 records) | PASS |
| 48 | No curve when fewer than 7 days are selected | PASS |
| 49 | Daily requests curve equals the daily counts (sum 35,164) | PASS |
| 50 | OLAP apex: requests, closed, resolution %, average days | PASS |
| 51 | OLAP 01a slice Brooklyn by category reproduced | PASS |
| 52 | OLAP 01b slice Street Light by borough reproduced | PASS |
| 53 | OLAP 01c slice weekend by category reproduced | PASS |
| 54 | OLAP 02a dice road+sidewalk, Brooklyn+Queens, 1-15 Jan reproduced | PASS |
| 55 | OLAP 02b dice DOT+DSNY, Manhattan+Bronx, weekdays reproduced | PASS |
| 56 | OLAP 03a roll-up borough and city total reproduced | PASS |
| 57 | OLAP 03b roll-up category type to group reproduced | PASS |
| 58 | OLAP 03c roll-up day to week reproduced | PASS |
| 59 | OLAP 04a drill level 1 (category group) reproduced | PASS |
| 60 | OLAP 04b drill level 2 (category in Lighting & Signals) reproduced | PASS |
| 61 | OLAP 04c drill level 3 (complaint type in Street Light) reproduced | PASS |
| 62 | OLAP 04d drill level 4 (top-10 descriptors) reproduced | PASS |
| 63 | OLAP 04e drill borough to ZIP (Brooklyn top 10) reproduced | PASS |
| 64 | OLAP 04f drill ZIP to grid cell (top ZIP) reproduced (request counts of the top-10 cells) | PASS |
| 65 | OLAP 05a pivot category x borough (requests) reproduced | PASS |
| 66 | OLAP 05b pivot category x borough (average days) reproduced | PASS |
| 67 | OLAP 05c pivot agency x weekday (requests) reproduced | PASS |
| 68 | 68 saved DBSCAN hotspots, 33,130 located requests behind the map | PASS |
| 69 | Hotspot filters use only the saved category and borough | PASS |
| 70 | Map filters: category, borough, ZIP and days narrow the density layer | PASS |
| 71 | Model comparison: 5 models, Gradient boosting test ROC-AUC 0.8947 | PASS |
| 72 | Feature importance: 13 features, Descriptor_Top first (0.1069) | PASS |
| 73 | Risk segments (30) and strong rules (22) load | PASS |
| 74 | Warehouse file unchanged by the data layer (SHA-256 before = after) | PASS |
