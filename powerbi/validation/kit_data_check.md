# Power BI kit - data check

Run: 2026-12-10 13:00   |   pandas 3.0.6, numpy 2.5.4
Result: **20 of 20 checks passed**

These checks prove the exported CSV files and the measure logic (re-written in pandas). They do **not** run DAX or Power BI.

| # | Check | Result |
|---|---|---|
| 1 | All 22 exported files match MANIFEST.csv (rows and SHA-256) | PASS |
| 2 | Foreign key Report_Date_Key -> Dim_Date.Date_Key: all 35,164 rows resolve | PASS |
| 3 | Foreign key Resolution_Date_Key -> Dim_Date.Date_Key: all 35,164 rows resolve | PASS |
| 4 | Foreign key Location_Key -> Dim_Location.Location_Key: all 35,164 rows resolve | PASS |
| 5 | Foreign key Category_Key -> Dim_Issue_Category.Category_Key: all 35,164 rows resolve | PASS |
| 6 | Foreign key Status_Key -> Dim_Status.Status_Key: all 35,164 rows resolve | PASS |
| 7 | Foreign key Department_Key -> Dim_Department.Department_Key: all 35,164 rows resolve | PASS |
| 8 | Issue_Count = 1 on every fact row (grain: one request) | PASS |
| 9 | Blank handling: resolution duration blank for unresolved requests, Is_Recurring blank without coordinates | PASS |
| 10 | Category_Short_Names covers every category once (unique keys for both relationships) | PASS |
| 11 | Borough_List unique and equal to the boroughs of Dim_Location | PASS |
| 12 | Hotspot categories and boroughs can be related to the helper tables | PASS |
| 13 | All days: the pandas version of the DAX measures equals the dashboard data layer (15 measures) | PASS |
| 14 | Days 1-15: the pandas version of the DAX measures equals the dashboard data layer (15 measures) | PASS |
| 15 | Days 16-31: the pandas version of the DAX measures equals the dashboard data layer (15 measures) | PASS |
| 16 | Days 10-20: the pandas version of the DAX measures equals the dashboard data layer (15 measures) | PASS |
| 17 | K10 by agency from the CSV files equals the K10 query result | PASS |
| 18 | K6 by category from the CSV files equals the K6 query result | PASS |
| 19 | K7 by borough from the CSV files equals the K7 query result | PASS |
| 20 | Hotspot figures: 68 hotspots; located requests 33,130; missing 5.8% | PASS |
