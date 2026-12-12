# FIXORA KPI Validation Results

*Produced by executing `database/kpi_validation_queries.sql` and `database/integrity_checks.sql` against the loaded warehouse during the ETL run on 2026-12-04 23:02. Values describe the real NYC 311 records of January 2025 in the FIXORA scope. No dashboards or Stage 3-7 analysis are included. K9/K10 use a 7-day reporting threshold chosen by the team, not an agency target.*

## 1. Integrity checks

| Check | Value / violations | Expected | Result |
|---|---|---|---|
| check_orphan_report_date | 0 | 0 | PASS |
| check_orphan_resolution_date | 0 | 0 | PASS |
| check_orphan_location | 0 | 0 | PASS |
| check_orphan_category | 0 | 0 | PASS |
| check_orphan_status | 0 | 0 | PASS |
| check_orphan_department | 0 | 0 | PASS |
| check_issue_count_equals_rows | 0 | 0 | PASS |
| check_duplicate_report_id | 0 | 0 | PASS |
| check_resolved_time_only_when_closed | 0 | 0 | PASS |
| check_negative_duration | 0 | 0 | PASS |
| check_unknown_location_has_no_coordinates | 0 | 0 | PASS |
| info_row_counts_fact | 35,164 | - | info |
| info_row_counts_dim_location | 17,705 | - | info |
| info_row_counts_dim_issue_category | 273 | - | info |
| info_row_counts_dim_department | 4 | - | info |
| info_row_counts_dim_date | 731 | - | info |

## 2. Independent cross-check (SQL vs pandas on the cleaned CSV)

| KPI query | SQL result | pandas recomputation | Check |
|---|---|---|---|
| K1_total_reported_issues | 35164.0 | 35164.0 | PASS |
| K2_open_issues | 797.0 | 797.0 | PASS |
| K3_resolved_issues | 34366.0 | 34366.0 | PASS |
| K4_issue_resolution_rate_pct | 97.73 | 97.73 | PASS |
| K5_avg_resolution_time_days | 7.86 | 7.86 | PASS |
| K6 (all categories) | 6.0 | 6.0 | PASS |
| K7 (all boroughs) | 6.0 | 6.0 | PASS |
| K8_recurring_issue_rate_pct | 24.46 | 24.46 | PASS |
| K9_resolved_within_7_days_pct | 85.19 | 85.19 | PASS |
| K10 (all departments, 5 measures) | 4.0 | 4.0 | PASS |

## 3. KPI query results

### Total Reported Issues (`K1_total_reported_issues`)

| total_reported_issues |
|---|
| 35,164 |

### Open Issues (`K2_open_issues`)

| open_issues |
|---|
| 797 |

### Resolved Issues (`K3_resolved_issues`)

| resolved_issues |
|---|
| 34,366 |

### Issue Resolution Rate (`K4_issue_resolution_rate_pct`)

| resolution_rate_pct |
|---|
| 97.73 |

### Average Resolution Time (`K5_avg_resolution_time_days`)

| avg_resolution_days |
|---|
| 7.86 |

### Average Resolution Time by Category (`K6_avg_resolution_time_by_category`)

| category_name | resolved_issues | avg_resolution_days |
|---|---|---|
| Street Light Condition | 2,323 | 36.12 |
| Sidewalk / Curb Condition | 2,658 | 22.23 |
| Traffic Signals & Street Signs | 5,348 | 7.37 |
| Water, Sewer & Drainage | 7,881 | 5.46 |
| Waste & Sanitation Condition | 10,490 | 2.81 |
| Street / Road Condition | 5,666 | 2.7 |

### Issues per Borough (`K7_issues_per_borough`)

| borough_name | issues | share_pct |
|---|---|---|
| Brooklyn | 11,723 | 33.34 |
| Queens | 10,555 | 30.02 |
| Manhattan | 5,038 | 14.33 |
| Bronx | 4,665 | 13.27 |
| Staten Island | 3,140 | 8.93 |
| Unspecified | 43 | 0.12 |

### Recurring Issue Rate (`K8_recurring_issue_rate_pct`)

| issues_with_known_location | recurring_issues | recurring_issue_rate_pct |
|---|---|---|
| 33,130 | 8,103 | 24.46 |

### Resolved Within 7 Days (`K9_resolved_within_7_days_pct`)

| resolved_with_duration | resolved_within_7_days_pct |
|---|---|
| 34,366 | 85.19 |

### Maintenance Department (Agency) Performance (`K10_department_performance`)

| department_code | issues | resolved_issues | resolution_rate_pct | avg_resolution_days | resolved_within_7_days_pct |
|---|---|---|---|---|---|
| DEP | 8,156 | 7,881 | 96.63 | 5.46 | 86.42 |
| DOT | 15,830 | 15,445 | 97.57 | 10.85 | 82.45 |
| DPR | 560 | 507 | 90.54 | 58.67 | 4.93 |
| DSNY | 10,618 | 10,533 | 99.2 | 2.83 | 92.17 |
