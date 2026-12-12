-- FIXORA Stage 3: OLAP operations on the star schema (REAL NYC 311 data, January 2025, FIXORA scope).
-- Standard SQL that runs on SQLite (executed by olap/run_olap.py). Each block starts with "-- NAME:".
-- Measures used in every query:
--   requests        = SUM(Issue_Count)
--   closed          = requests whose status is Closed (Dim_Status.Is_Resolved = 1)
--   resolution_pct  = closed / requests * 100                                  (KPI K4)
--   avg_days        = AVG(Resolution_Duration_Hours) / 24 over Closed requests (KPI K5)
--   within7d_pct    = Closed with duration <= 168 h / Closed with a duration * 100 (KPI K9; 7 days is a team threshold)
-- SQLite has no ROLLUP / CUBE / GROUPING SETS, so roll-up levels are produced with UNION ALL.
-- PostgreSQL equivalents (GROUP BY ROLLUP) are shown as comments in the roll-up section; they were NOT executed.

-- =====================================================================================
-- 0. BASE CUBE (reference): the grand total at the apex of every hierarchy
-- =====================================================================================
-- NAME: OLAP_00_apex_all_measures
SELECT SUM(f.Issue_Count)                                                            AS requests,
       SUM(s.Is_Resolved)                                                            AS closed,
       ROUND(100.0 * SUM(s.Is_Resolved) / SUM(f.Issue_Count), 2)                     AS resolution_pct,
       ROUND(AVG(f.Resolution_Duration_Hours) / 24.0, 2)                             AS avg_days,
       ROUND(100.0 * SUM(CASE WHEN f.Resolution_Duration_Hours <= 168 THEN 1 ELSE 0 END)
             / COUNT(f.Resolution_Duration_Hours), 2)                                AS within7d_pct
FROM Fact_Urban_Issues f
JOIN Dim_Status s ON s.Status_Key = f.Status_Key;

-- =====================================================================================
-- 1. SLICE: fix ONE dimension member, the cube loses one dimension
-- =====================================================================================
-- NAME: OLAP_01a_slice_borough_brooklyn_by_category
-- Slice on Dim_Location.Borough_Name = 'Brooklyn'; remaining dimension shown: category.
SELECT c.Category_Name,
       SUM(f.Issue_Count)                                        AS requests,
       SUM(s.Is_Resolved)                                        AS closed,
       ROUND(100.0 * SUM(s.Is_Resolved) / SUM(f.Issue_Count), 2) AS resolution_pct,
       ROUND(AVG(f.Resolution_Duration_Hours) / 24.0, 2)         AS avg_days
FROM Fact_Urban_Issues f
JOIN Dim_Location       l ON l.Location_Key = f.Location_Key
JOIN Dim_Issue_Category c ON c.Category_Key = f.Category_Key
JOIN Dim_Status         s ON s.Status_Key   = f.Status_Key
WHERE l.Borough_Name = 'Brooklyn'
GROUP BY c.Category_Name
ORDER BY requests DESC;

-- NAME: OLAP_01b_slice_category_street_light_by_borough
-- Slice on Dim_Issue_Category.Category_Code = 'LGHT' (Street Light Condition); remaining dimension: borough.
SELECT l.Borough_Name,
       SUM(f.Issue_Count)                                        AS requests,
       SUM(s.Is_Resolved)                                        AS closed,
       ROUND(100.0 * SUM(s.Is_Resolved) / SUM(f.Issue_Count), 2) AS resolution_pct,
       ROUND(AVG(f.Resolution_Duration_Hours) / 24.0, 2)         AS avg_days
FROM Fact_Urban_Issues f
JOIN Dim_Location       l ON l.Location_Key = f.Location_Key
JOIN Dim_Issue_Category c ON c.Category_Key = f.Category_Key
JOIN Dim_Status         s ON s.Status_Key   = f.Status_Key
WHERE c.Category_Code = 'LGHT'
GROUP BY l.Borough_Name
ORDER BY requests DESC;

-- NAME: OLAP_01c_slice_weekend_by_category
-- Slice on Dim_Date.Is_Weekend = 1 (created date); remaining dimension: category.
SELECT c.Category_Name,
       SUM(f.Issue_Count) AS requests
FROM Fact_Urban_Issues f
JOIN Dim_Date           d ON d.Date_Key     = f.Report_Date_Key
JOIN Dim_Issue_Category c ON c.Category_Key = f.Category_Key
WHERE d.Is_Weekend = 1
GROUP BY c.Category_Name
ORDER BY requests DESC;

-- =====================================================================================
-- 2. DICE: restrict SEVERAL dimensions at once (a sub-cube)
-- =====================================================================================
-- NAME: OLAP_02a_dice_road_sidewalk_brooklyn_queens_1_to_15_jan
-- Dice: Category in {ROAD, SIDE} AND Borough in {Brooklyn, Queens} AND created 2025-01-01..2025-01-15.
-- (Data sufficiency report counts 2,931 records for this sub-cube.)
SELECT c.Category_Name,
       l.Borough_Name,
       SUM(f.Issue_Count)                                        AS requests,
       SUM(s.Is_Resolved)                                        AS closed,
       ROUND(100.0 * SUM(s.Is_Resolved) / SUM(f.Issue_Count), 2) AS resolution_pct,
       ROUND(AVG(f.Resolution_Duration_Hours) / 24.0, 2)         AS avg_days
FROM Fact_Urban_Issues f
JOIN Dim_Date           d ON d.Date_Key     = f.Report_Date_Key
JOIN Dim_Location       l ON l.Location_Key = f.Location_Key
JOIN Dim_Issue_Category c ON c.Category_Key = f.Category_Key
JOIN Dim_Status         s ON s.Status_Key   = f.Status_Key
WHERE c.Category_Code IN ('ROAD', 'SIDE')
  AND l.Borough_Name  IN ('Brooklyn', 'Queens')
  AND d.Full_Date BETWEEN '2025-01-01' AND '2025-01-15'
GROUP BY c.Category_Name, l.Borough_Name
ORDER BY c.Category_Name, l.Borough_Name;

-- NAME: OLAP_02b_dice_dot_dsny_weekdays_manhattan_bronx
-- Dice: Agency in {DOT, DSNY} AND Borough in {Manhattan, Bronx} AND weekday requests only.
SELECT dp.Department_Code,
       l.Borough_Name,
       SUM(f.Issue_Count)                                        AS requests,
       SUM(s.Is_Resolved)                                        AS closed,
       ROUND(100.0 * SUM(s.Is_Resolved) / SUM(f.Issue_Count), 2) AS resolution_pct,
       ROUND(AVG(f.Resolution_Duration_Hours) / 24.0, 2)         AS avg_days
FROM Fact_Urban_Issues f
JOIN Dim_Date       d  ON d.Date_Key        = f.Report_Date_Key
JOIN Dim_Location   l  ON l.Location_Key    = f.Location_Key
JOIN Dim_Department dp ON dp.Department_Key = f.Department_Key
JOIN Dim_Status     s  ON s.Status_Key      = f.Status_Key
WHERE dp.Department_Code IN ('DOT', 'DSNY')
  AND l.Borough_Name     IN ('Manhattan', 'Bronx')
  AND d.Is_Weekend = 0
GROUP BY dp.Department_Code, l.Borough_Name
ORDER BY dp.Department_Code, l.Borough_Name;

-- =====================================================================================
-- 3. ROLL-UP: aggregate UP a hierarchy (less detail)
-- =====================================================================================
-- Location hierarchy: Grid cell -> ZIP -> Borough -> City.   Category hierarchy: Descriptor -> Complaint type -> Category -> Group.
-- Time hierarchy: Day -> Week (Month/Quarter/Year have one member each in this data, so they add no comparison).

-- NAME: OLAP_03a_rollup_location_borough_zip_city
-- Levels: (Borough, ZIP) -> (Borough) -> (City). Subtotal rows have 'ALL' in the rolled-up column.
-- PostgreSQL equivalent (not executed): GROUP BY ROLLUP (l.Borough_Name, l.Incident_Zip)
SELECT Borough_Name, Incident_Zip, requests, avg_days FROM (
    SELECT l.Borough_Name AS Borough_Name, l.Incident_Zip AS Incident_Zip,
           SUM(f.Issue_Count) AS requests, ROUND(AVG(f.Resolution_Duration_Hours) / 24.0, 2) AS avg_days,
           0 AS lvl
    FROM Fact_Urban_Issues f JOIN Dim_Location l ON l.Location_Key = f.Location_Key
    GROUP BY l.Borough_Name, l.Incident_Zip
    UNION ALL
    SELECT l.Borough_Name, 'ALL', SUM(f.Issue_Count), ROUND(AVG(f.Resolution_Duration_Hours) / 24.0, 2), 1
    FROM Fact_Urban_Issues f JOIN Dim_Location l ON l.Location_Key = f.Location_Key
    GROUP BY l.Borough_Name
    UNION ALL
    SELECT 'ALL', 'ALL', SUM(f.Issue_Count), ROUND(AVG(f.Resolution_Duration_Hours) / 24.0, 2), 2
    FROM Fact_Urban_Issues f
)
WHERE lvl >= 1            -- show only the rolled-up levels (borough subtotals + city total); ZIP detail is the drill-down below
ORDER BY (Borough_Name = 'ALL'), requests DESC;

-- NAME: OLAP_03b_rollup_category_type_to_group
-- Levels: Complaint type (27) -> Category (6) -> Group (4) -> All. Shows the three rolled-up levels.
SELECT level_name, member, requests, closed, resolution_pct, avg_days FROM (
    SELECT 'Category Group' AS level_name, c.Category_Group AS member, 1 AS ord,
           SUM(f.Issue_Count) AS requests, SUM(s.Is_Resolved) AS closed,
           ROUND(100.0 * SUM(s.Is_Resolved) / SUM(f.Issue_Count), 2) AS resolution_pct,
           ROUND(AVG(f.Resolution_Duration_Hours) / 24.0, 2) AS avg_days
    FROM Fact_Urban_Issues f
    JOIN Dim_Issue_Category c ON c.Category_Key = f.Category_Key
    JOIN Dim_Status s ON s.Status_Key = f.Status_Key
    GROUP BY c.Category_Group
    UNION ALL
    SELECT 'Category', c.Category_Name, 2,
           SUM(f.Issue_Count), SUM(s.Is_Resolved),
           ROUND(100.0 * SUM(s.Is_Resolved) / SUM(f.Issue_Count), 2),
           ROUND(AVG(f.Resolution_Duration_Hours) / 24.0, 2)
    FROM Fact_Urban_Issues f
    JOIN Dim_Issue_Category c ON c.Category_Key = f.Category_Key
    JOIN Dim_Status s ON s.Status_Key = f.Status_Key
    GROUP BY c.Category_Name
    UNION ALL
    SELECT 'All', 'ALL', 3,
           SUM(f.Issue_Count), SUM(s.Is_Resolved),
           ROUND(100.0 * SUM(s.Is_Resolved) / SUM(f.Issue_Count), 2),
           ROUND(AVG(f.Resolution_Duration_Hours) / 24.0, 2)
    FROM Fact_Urban_Issues f JOIN Dim_Status s ON s.Status_Key = f.Status_Key
)
ORDER BY ord, requests DESC;

-- NAME: OLAP_03c_rollup_time_day_to_week
-- Levels: Day -> ISO week (Week_Of_Year). January 2025 touches 5 ISO weeks (week 1 and week 5 are partial).
SELECT d.Week_Of_Year,
       MIN(d.Full_Date)                                          AS first_day_in_data,
       MAX(d.Full_Date)                                          AS last_day_in_data,
       COUNT(DISTINCT d.Date_Key)                                AS days_with_requests,
       SUM(f.Issue_Count)                                        AS requests,
       ROUND(1.0 * SUM(f.Issue_Count) / COUNT(DISTINCT d.Date_Key), 1) AS requests_per_day,
       ROUND(AVG(f.Resolution_Duration_Hours) / 24.0, 2)         AS avg_days
FROM Fact_Urban_Issues f
JOIN Dim_Date d ON d.Date_Key = f.Report_Date_Key
GROUP BY d.Week_Of_Year
ORDER BY d.Week_Of_Year;

-- =====================================================================================
-- 4. DRILL-DOWN: go DOWN a hierarchy (more detail), following the largest member at each step
-- =====================================================================================
-- Path A (category hierarchy): Group -> Category -> Complaint type -> Descriptor.
-- We follow the SLOWEST group at each step: Lighting & Signals (16.1 days) -> Street Light Condition (36.1 days).
-- NAME: OLAP_04a_drill_level1_category_group
SELECT c.Category_Group, SUM(f.Issue_Count) AS requests,
       ROUND(AVG(f.Resolution_Duration_Hours) / 24.0, 2) AS avg_days
FROM Fact_Urban_Issues f JOIN Dim_Issue_Category c ON c.Category_Key = f.Category_Key
GROUP BY c.Category_Group ORDER BY avg_days DESC;

-- NAME: OLAP_04b_drill_level2_category_within_lighting_signals
SELECT c.Category_Group, c.Category_Name, SUM(f.Issue_Count) AS requests,
       ROUND(AVG(f.Resolution_Duration_Hours) / 24.0, 2) AS avg_days
FROM Fact_Urban_Issues f JOIN Dim_Issue_Category c ON c.Category_Key = f.Category_Key
WHERE c.Category_Group = 'Lighting & Signals'
GROUP BY c.Category_Group, c.Category_Name ORDER BY avg_days DESC;

-- NAME: OLAP_04c_drill_level3_complaint_type_within_street_light
-- This level has a single member for Street Light Condition (the source complaint_type has the same name).
SELECT c.Category_Name, c.Complaint_Type, SUM(f.Issue_Count) AS requests,
       ROUND(AVG(f.Resolution_Duration_Hours) / 24.0, 2) AS avg_days
FROM Fact_Urban_Issues f JOIN Dim_Issue_Category c ON c.Category_Key = f.Category_Key
WHERE c.Category_Name = 'Street Light Condition'
GROUP BY c.Category_Name, c.Complaint_Type ORDER BY requests DESC;

-- NAME: OLAP_04d_drill_level4_descriptor_within_street_light
-- Ten most frequent descriptors; avg_days uses Closed requests only, so small counts are unstable.
SELECT c.Complaint_Type, c.Descriptor, SUM(f.Issue_Count) AS requests,
       ROUND(AVG(f.Resolution_Duration_Hours) / 24.0, 2) AS avg_days
FROM Fact_Urban_Issues f JOIN Dim_Issue_Category c ON c.Category_Key = f.Category_Key
WHERE c.Complaint_Type = 'Street Light Condition'
GROUP BY c.Complaint_Type, c.Descriptor ORDER BY requests DESC LIMIT 10;

-- Path B (location hierarchy): Borough -> ZIP -> Grid cell, for the busiest borough (Brooklyn).
-- NAME: OLAP_04e_drill_borough_to_zip_brooklyn_top10
SELECT l.Borough_Name, l.Incident_Zip, SUM(f.Issue_Count) AS requests,
       ROUND(AVG(f.Resolution_Duration_Hours) / 24.0, 2) AS avg_days
FROM Fact_Urban_Issues f JOIN Dim_Location l ON l.Location_Key = f.Location_Key
WHERE l.Borough_Name = 'Brooklyn'
GROUP BY l.Borough_Name, l.Incident_Zip ORDER BY requests DESC LIMIT 10;

-- NAME: OLAP_04f_drill_zip_to_grid_cell_top_zip
-- Grid cells (~100 m) of the top Brooklyn ZIP; 'UNKNOWN' cells are excluded.
SELECT l.Incident_Zip, l.Grid_Cell_ID, SUM(f.Issue_Count) AS requests,
       ROUND(AVG(f.Resolution_Duration_Hours) / 24.0, 2) AS avg_days
FROM Fact_Urban_Issues f JOIN Dim_Location l ON l.Location_Key = f.Location_Key
WHERE l.Borough_Name = 'Brooklyn'
  AND l.Incident_Zip = (
        SELECT l2.Incident_Zip FROM Fact_Urban_Issues f2
        JOIN Dim_Location l2 ON l2.Location_Key = f2.Location_Key
        WHERE l2.Borough_Name = 'Brooklyn'
        GROUP BY l2.Incident_Zip ORDER BY SUM(f2.Issue_Count) DESC LIMIT 1)
  AND l.Grid_Cell_ID <> 'UNKNOWN'
GROUP BY l.Incident_Zip, l.Grid_Cell_ID ORDER BY requests DESC LIMIT 10;

-- =====================================================================================
-- 5. PIVOT: rotate dimensions onto rows and columns (cross-tab)
-- =====================================================================================
-- NAME: OLAP_05a_pivot_category_x_borough_requests
-- Rows = category, columns = borough, cell = number of requests. 'Unspecified' borough (43 requests) is kept as a column.
SELECT c.Category_Name,
       SUM(CASE WHEN l.Borough_Name = 'Bronx'         THEN f.Issue_Count ELSE 0 END) AS Bronx,
       SUM(CASE WHEN l.Borough_Name = 'Brooklyn'      THEN f.Issue_Count ELSE 0 END) AS Brooklyn,
       SUM(CASE WHEN l.Borough_Name = 'Manhattan'     THEN f.Issue_Count ELSE 0 END) AS Manhattan,
       SUM(CASE WHEN l.Borough_Name = 'Queens'        THEN f.Issue_Count ELSE 0 END) AS Queens,
       SUM(CASE WHEN l.Borough_Name = 'Staten Island' THEN f.Issue_Count ELSE 0 END) AS Staten_Island,
       SUM(CASE WHEN l.Borough_Name = 'Unspecified'   THEN f.Issue_Count ELSE 0 END) AS Unspecified,
       SUM(f.Issue_Count) AS Total
FROM Fact_Urban_Issues f
JOIN Dim_Location       l ON l.Location_Key = f.Location_Key
JOIN Dim_Issue_Category c ON c.Category_Key = f.Category_Key
GROUP BY c.Category_Name
ORDER BY Total DESC;

-- NAME: OLAP_05b_pivot_category_x_borough_avg_days
-- Same pivot, cell = average resolution days (Closed requests). NULL (shown blank) = no closed request in the cell.
SELECT c.Category_Name,
       ROUND(AVG(CASE WHEN l.Borough_Name = 'Bronx'         THEN f.Resolution_Duration_Hours END) / 24.0, 2) AS Bronx,
       ROUND(AVG(CASE WHEN l.Borough_Name = 'Brooklyn'      THEN f.Resolution_Duration_Hours END) / 24.0, 2) AS Brooklyn,
       ROUND(AVG(CASE WHEN l.Borough_Name = 'Manhattan'     THEN f.Resolution_Duration_Hours END) / 24.0, 2) AS Manhattan,
       ROUND(AVG(CASE WHEN l.Borough_Name = 'Queens'        THEN f.Resolution_Duration_Hours END) / 24.0, 2) AS Queens,
       ROUND(AVG(CASE WHEN l.Borough_Name = 'Staten Island' THEN f.Resolution_Duration_Hours END) / 24.0, 2) AS Staten_Island,
       ROUND(AVG(f.Resolution_Duration_Hours) / 24.0, 2) AS All_Boroughs
FROM Fact_Urban_Issues f
JOIN Dim_Location       l ON l.Location_Key = f.Location_Key
JOIN Dim_Issue_Category c ON c.Category_Key = f.Category_Key
GROUP BY c.Category_Name
ORDER BY All_Boroughs DESC;

-- NAME: OLAP_05c_pivot_department_x_weekday_requests
-- Pivot on a different pair of axes: rows = agency, columns = day of week (created date).
SELECT dp.Department_Code,
       SUM(CASE WHEN d.Day_Name = 'Monday'    THEN f.Issue_Count ELSE 0 END) AS Mon,
       SUM(CASE WHEN d.Day_Name = 'Tuesday'   THEN f.Issue_Count ELSE 0 END) AS Tue,
       SUM(CASE WHEN d.Day_Name = 'Wednesday' THEN f.Issue_Count ELSE 0 END) AS Wed,
       SUM(CASE WHEN d.Day_Name = 'Thursday'  THEN f.Issue_Count ELSE 0 END) AS Thu,
       SUM(CASE WHEN d.Day_Name = 'Friday'    THEN f.Issue_Count ELSE 0 END) AS Fri,
       SUM(CASE WHEN d.Day_Name = 'Saturday'  THEN f.Issue_Count ELSE 0 END) AS Sat,
       SUM(CASE WHEN d.Day_Name = 'Sunday'    THEN f.Issue_Count ELSE 0 END) AS Sun,
       SUM(f.Issue_Count) AS Total
FROM Fact_Urban_Issues f
JOIN Dim_Date       d  ON d.Date_Key        = f.Report_Date_Key
JOIN Dim_Department dp ON dp.Department_Key = f.Department_Key
GROUP BY dp.Department_Code
ORDER BY Total DESC;
