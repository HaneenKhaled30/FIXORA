-- FIXORA post-load integrity checks. Each block must return a single column.
-- A block marked "-- EXPECT: 0" passes only if its value is 0. Blocks named info_* just report a value.

-- NAME: check_orphan_report_date
-- EXPECT: 0
SELECT COUNT(*) AS violations FROM Fact_Urban_Issues f LEFT JOIN Dim_Date d ON d.date_key = f.report_date_key WHERE d.date_key IS NULL;

-- NAME: check_orphan_resolution_date
-- EXPECT: 0
SELECT COUNT(*) AS violations FROM Fact_Urban_Issues f LEFT JOIN Dim_Date d ON d.date_key = f.resolution_date_key WHERE d.date_key IS NULL;

-- NAME: check_orphan_location
-- EXPECT: 0
SELECT COUNT(*) AS violations FROM Fact_Urban_Issues f LEFT JOIN Dim_Location d ON d.location_key = f.location_key WHERE d.location_key IS NULL;

-- NAME: check_orphan_category
-- EXPECT: 0
SELECT COUNT(*) AS violations FROM Fact_Urban_Issues f LEFT JOIN Dim_Issue_Category d ON d.category_key = f.category_key WHERE d.category_key IS NULL;

-- NAME: check_orphan_status
-- EXPECT: 0
SELECT COUNT(*) AS violations FROM Fact_Urban_Issues f LEFT JOIN Dim_Status d ON d.status_key = f.status_key WHERE d.status_key IS NULL;

-- NAME: check_orphan_department
-- EXPECT: 0
SELECT COUNT(*) AS violations FROM Fact_Urban_Issues f LEFT JOIN Dim_Department d ON d.department_key = f.department_key WHERE d.department_key IS NULL;

-- NAME: check_issue_count_equals_rows
-- EXPECT: 0
SELECT ABS(COUNT(*) - SUM(issue_count)) AS violations FROM Fact_Urban_Issues;

-- NAME: check_duplicate_report_id
-- EXPECT: 0
SELECT COUNT(*) - COUNT(DISTINCT report_id) AS violations FROM Fact_Urban_Issues;

-- NAME: check_resolved_time_only_when_closed
-- EXPECT: 0
SELECT COUNT(*) AS violations FROM Fact_Urban_Issues f JOIN Dim_Status s ON s.status_key = f.status_key
WHERE (s.is_resolved = 0 AND (f.resolved_time IS NOT NULL OR f.resolution_duration_hours IS NOT NULL OR f.resolution_date_key <> 0))
   OR (s.is_resolved = 1 AND f.resolved_time IS NOT NULL AND (f.resolution_duration_hours IS NULL OR f.resolution_date_key = 0));

-- NAME: check_negative_duration
-- EXPECT: 0
SELECT COUNT(*) AS violations FROM Fact_Urban_Issues WHERE resolution_duration_hours < 0;

-- NAME: check_unknown_location_has_no_coordinates
-- EXPECT: 0
SELECT COUNT(*) AS violations FROM Fact_Urban_Issues f JOIN Dim_Location l ON l.location_key = f.location_key
WHERE (l.grid_cell_id = 'UNKNOWN' AND (f.report_latitude IS NOT NULL OR f.is_recurring IS NOT NULL))
   OR (l.grid_cell_id <> 'UNKNOWN' AND (f.report_latitude IS NULL OR f.report_longitude IS NULL OR f.is_recurring IS NULL));

-- NAME: info_row_counts_fact
SELECT COUNT(*) AS value FROM Fact_Urban_Issues;

-- NAME: info_row_counts_dim_location
SELECT COUNT(*) AS value FROM Dim_Location;

-- NAME: info_row_counts_dim_issue_category
SELECT COUNT(*) AS value FROM Dim_Issue_Category;

-- NAME: info_row_counts_dim_department
SELECT COUNT(*) AS value FROM Dim_Department;

-- NAME: info_row_counts_dim_date
SELECT COUNT(*) AS value FROM Dim_Date;
