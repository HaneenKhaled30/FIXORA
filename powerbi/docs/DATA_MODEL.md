# Data model

The report uses the warehouse star schema (Stage 2, `diagrams/star_schema.png`) plus two helper tables and the saved result tables.

## Star schema tables (load as they are)

| Table | Rows | Key | Notes |
|---|---:|---|---|
| `Fact_Urban_Issues` | 35,164 | `Issue_Key` | one row = one 311 request in scope; `Issue_Count` is always 1; `Resolution_Duration_Hours` is blank unless the request is Closed; `Is_Recurring` is blank when the request has no coordinates |
| `Dim_Date` | 731 | `Date_Key` | includes Date_Key 0 = "not resolved" (used by `Resolution_Date_Key`) |
| `Dim_Location` | 17,705 | `Location_Key` | grid cell (about 100 m), ZIP, borough, city |
| `Dim_Issue_Category` | 273 | `Category_Key` | category group, category, complaint type, descriptor |
| `Dim_Status` | 7 | `Status_Key` | `Is_Open`, `Is_Resolved` (resolved = status Closed) |
| `Dim_Department` | 4 | `Department_Key` | DEP, DOT, DPR, DSNY |

## Helper tables (derived from the warehouse, no new values)

| Table | Rows | Purpose |
|---|---:|---|
| `Category_Short_Names` | 6 | approved short names (D25); `Category_Name` is unique, so it can be the "one" side of two relationships |
| `Borough_List` | 6 | unique boroughs, so one borough slicer can filter the fact table and the hotspots |

## Relationships (Model view, all single direction, filter flows from the "one" side)

| From (one) | To (many) | Active | Why |
|---|---|---|---|
| `Dim_Date[Date_Key]` | `Fact_Urban_Issues[Report_Date_Key]` | yes | day filter = date the request was created |
| `Dim_Date[Date_Key]` | `Fact_Urban_Issues[Resolution_Date_Key]` | **no** (inactive) | role-playing date; use `USERELATIONSHIP` only if you want resolution-date analysis (not used by the approved measures) |
| `Dim_Location[Location_Key]` | `Fact_Urban_Issues[Location_Key]` | yes | |
| `Dim_Issue_Category[Category_Key]` | `Fact_Urban_Issues[Category_Key]` | yes | |
| `Dim_Status[Status_Key]` | `Fact_Urban_Issues[Status_Key]` | yes | |
| `Dim_Department[Department_Key]` | `Fact_Urban_Issues[Department_Key]` | yes | |
| `Category_Short_Names[Category_Name]` | `Dim_Issue_Category[Category_Name]` | yes | short names and one category slicer |
| `Category_Short_Names[Category_Name]` | `Hotspots_DBSCAN[main_category]` | yes | the category filter also filters the hotspots (D28) |
| `Borough_List[Borough_Name]` | `Dim_Location[Borough_Name]` | yes | |
| `Borough_List[Borough_Name]` | `Hotspots_DBSCAN[borough]` | yes | the borough filter filters both layers (D29) |
| `Stage7_Insights[Insight_ID]` | `Stage7_Evidence[Insight_ID]` | yes | evidence of the selected insight |

If Power BI reports an ambiguous path for the two category (or borough) relationships, make the relationship to `Hotspots_DBSCAN` the
inactive one and use a visual-level filter, or keep separate slicers; the hotspot filter rules of D28/D29 stay the same.

**Deliberately without relationship:** `Hotspots_DBSCAN` to `Dim_Date` and to `Dim_Location[Incident_Zip]`. The day and ZIP filters therefore
change the heat/bubble map of requests only, never the hotspot figures (D28, D29). The DBSCAN hotspots are the saved Stage 5 result and are not re-computed.

**Tables without relationships (flat result tables):** `Model_Comparison`, `Model_Robustness`, `Feature_Importance`, `Risk_Segments`,
`Rules_Strong`, `Rules_All_Target`, `Stage4_Resolution_By_Category`, `Stage4_Resolution_By_Agency`, `Stage4_Resolution_By_Borough`, `Stage4_Statistical_Tests`.
(Rename the queries to these names, without `.csv`; the file names in `data/` carry the same names.)

## Hierarchies (create in Model view; used for roll-up and drill-down)

| Hierarchy | Table | Levels (top to bottom) |
|---|---|---|
| Category Hierarchy | `Dim_Issue_Category` | Category_Group > Category_Name > Complaint_Type > Descriptor |
| Location Hierarchy | `Dim_Location` | Borough_Name > Incident_Zip > Grid_Cell_ID |
| Time Hierarchy | `Dim_Date` | Week_Of_Year > Day_Of_Month |

## Calculated columns

`Hour Band` on the fact table and `Day Type` on `Dim_Date` (definitions at the end of `dax/fixora_measures.dax`).

## Data types to set in Power Query

| Column(s) | Type |
|---|---|
| `Dim_Date[Full_Date]` | Date |
| `Fact_Urban_Issues[Reported_Time]`, `[Resolved_Time]` | Date/Time |
| `Fact_Urban_Issues[Report_Latitude]`, `[Report_Longitude]`, `Dim_Location[Cell_Center_*]` | Decimal number; set *Data category* to Latitude / Longitude |
| `Fact_Urban_Issues[Resolution_Duration_Hours]` | Decimal number (empty cells stay null) |
| `Dim_Location[Incident_Zip]` | Text (do not convert to number); set Data category to Postal Code if you wish |
| all `*_Key`, `Issue_Count`, `Is_*`, `Report_Hour` | Whole number |
| `Dim_Date[Date_Key]` etc. | Whole number (20250101 is a key, not a date) |
