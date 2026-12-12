# Measures and their origin

All measures are in `dax/fixora_measures.dax`. K1-K10 come from `database/kpi_validation_queries.sql` (Stage 2); the other measures implement approved decisions.
The full-month value is what the dashboard shows (verified against the saved Stage 1-5 results); `validation/expected_values.csv` has the same values per day range.

| Measure | SQL / decision | Value, whole month |
|---|---|---:|
| K1 Total Reported Issues | K1 | 35,164 |
| K2 Open Issues | K2 (`Dim_Status.Is_Open = 1`) | 797 |
| K3 Resolved Issues | K3 (`Is_Resolved = 1`, status Closed) | 34,366 |
| K4 Resolution Rate % | K4 | 97.73 |
| K5 Avg Resolution Days | K5 (closed requests with a duration) | 7.86 |
| Median Resolution Days | D8 (shown next to K5) | 1.12 (displayed as 1.1) |
| K6 Resolved With Duration; K5 by category | K6 (use K5 by `Category_Name`) | by category |
| K7 Share of Issues % | K7 (use by `Borough_Name`) | by borough |
| K8 Issues With Known Location / Recurring Issues / Recurring Rate % | K8 | 33,130 / 8,103 / 24.46 |
| Resolved Within 7 Days; K9 Resolved Within 7 Days % | K9 (168 h threshold, a team choice) | 85.19 |
| K10 | K1, K3, K4, K5, K9 by `Dim_Department[Department_Code]` | by agency |
| Delayed Over 7 Days; Delayed % Among Closed Requests | D20 | 5,088; 14.81 (shown as 14.8%, 5,088 / 34,366) |
| Delayed % Among All Requests | D20 | 14.47 (shown as 14.5%, 5,088 / 35,164) |
| Not Closed Issues; Unspecified Status Issues | D20 | 798; 1 |
| Located Requests; Missing Coordinates % | Maps notes | 33,130; 5.8 |
| Hotspot Count; Hotspot Requests | saved Stage 5 DBSCAN | 68; 3,060 |

Why the blank handling matters: `Resolution_Duration_Hours` is blank for requests that are not closed and `Is_Recurring` is blank for requests without
coordinates. In DAX a blank compares as 0, so the "within / over 7 days" measures exclude blanks explicitly (`NOT ISBLANK`).
