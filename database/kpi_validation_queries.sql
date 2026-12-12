-- FIXORA KPI validation queries (Stage 1 KPIs K1-K10 calculated from the Stage 2 star schema,
-- loaded with REAL NYC 311 records, January 2025, FIXORA scope).
-- Standard SQL that runs on both SQLite and PostgreSQL. These queries VALIDATE that the KPIs are
-- computable from the warehouse; they are not dashboards. Each block starts with "-- NAME:".
-- Open = Dim_Status.Is_Open = 1; Resolved = status Closed (Is_Resolved = 1).
-- K9/K10 use a 168-hour (7-day) reporting threshold chosen by the project team: it is NOT an agency target.

-- NAME: K1_total_reported_issues
SELECT SUM(f.issue_count) AS total_reported_issues
FROM Fact_Urban_Issues f;

-- NAME: K2_open_issues
SELECT SUM(f.issue_count) AS open_issues
FROM Fact_Urban_Issues f
JOIN Dim_Status s ON s.status_key = f.status_key
WHERE s.is_open = 1;

-- NAME: K3_resolved_issues
SELECT SUM(f.issue_count) AS resolved_issues
FROM Fact_Urban_Issues f
JOIN Dim_Status s ON s.status_key = f.status_key
WHERE s.is_resolved = 1;

-- NAME: K4_issue_resolution_rate_pct
SELECT ROUND(100.0 * SUM(CASE WHEN s.is_resolved = 1 THEN f.issue_count ELSE 0 END)
             / SUM(f.issue_count), 2) AS resolution_rate_pct
FROM Fact_Urban_Issues f
JOIN Dim_Status s ON s.status_key = f.status_key;

-- NAME: K5_avg_resolution_time_days
SELECT ROUND(AVG(f.resolution_duration_hours) / 24.0, 2) AS avg_resolution_days
FROM Fact_Urban_Issues f
JOIN Dim_Status s ON s.status_key = f.status_key
WHERE s.is_resolved = 1 AND f.resolution_duration_hours IS NOT NULL;

-- NAME: K6_avg_resolution_time_by_category
SELECT c.category_name,
       COUNT(*) AS resolved_issues,
       ROUND(AVG(f.resolution_duration_hours) / 24.0, 2) AS avg_resolution_days
FROM Fact_Urban_Issues f
JOIN Dim_Status s ON s.status_key = f.status_key
JOIN Dim_Issue_Category c ON c.category_key = f.category_key
WHERE s.is_resolved = 1 AND f.resolution_duration_hours IS NOT NULL
GROUP BY c.category_name
ORDER BY avg_resolution_days DESC;

-- NAME: K7_issues_per_borough
SELECT l.borough_name,
       SUM(f.issue_count) AS issues,
       ROUND(100.0 * SUM(f.issue_count) / (SELECT SUM(issue_count) FROM Fact_Urban_Issues), 2) AS share_pct
FROM Fact_Urban_Issues f
JOIN Dim_Location l ON l.location_key = f.location_key
GROUP BY l.borough_name
ORDER BY issues DESC;

-- NAME: K8_recurring_issue_rate_pct
-- Only issues with a known grid cell can be evaluated (is_recurring is NULL otherwise).
SELECT COUNT(f.is_recurring) AS issues_with_known_location,
       SUM(f.is_recurring) AS recurring_issues,
       ROUND(100.0 * SUM(f.is_recurring) / COUNT(f.is_recurring), 2) AS recurring_issue_rate_pct
FROM Fact_Urban_Issues f;

-- NAME: K9_resolved_within_7_days_pct
SELECT SUM(CASE WHEN f.resolution_duration_hours IS NOT NULL THEN 1 ELSE 0 END) AS resolved_with_duration,
       ROUND(100.0 * SUM(CASE WHEN f.resolution_duration_hours <= 168 THEN 1 ELSE 0 END)
             / NULLIF(SUM(CASE WHEN f.resolution_duration_hours IS NOT NULL THEN 1 ELSE 0 END), 0), 2) AS resolved_within_7_days_pct
FROM Fact_Urban_Issues f
JOIN Dim_Status s ON s.status_key = f.status_key
WHERE s.is_resolved = 1;

-- NAME: K10_department_performance
SELECT d.department_code,
       SUM(f.issue_count) AS issues,
       SUM(CASE WHEN s.is_resolved = 1 THEN 1 ELSE 0 END) AS resolved_issues,
       ROUND(100.0 * SUM(CASE WHEN s.is_resolved = 1 THEN 1 ELSE 0 END) / SUM(f.issue_count), 2) AS resolution_rate_pct,
       ROUND(AVG(CASE WHEN s.is_resolved = 1 THEN f.resolution_duration_hours END) / 24.0, 2) AS avg_resolution_days,
       ROUND(100.0 * SUM(CASE WHEN s.is_resolved = 1 AND f.resolution_duration_hours <= 168 THEN 1 ELSE 0 END)
             / NULLIF(SUM(CASE WHEN s.is_resolved = 1 AND f.resolution_duration_hours IS NOT NULL THEN 1 ELSE 0 END), 0), 2) AS resolved_within_7_days_pct
FROM Fact_Urban_Issues f
JOIN Dim_Department d ON d.department_key = f.department_key
JOIN Dim_Status s ON s.status_key = f.status_key
GROUP BY d.department_code
ORDER BY d.department_code;
