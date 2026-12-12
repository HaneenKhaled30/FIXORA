# FIXORA — Smart Urban Problem Reporting & Analysis

*Business Intelligence & Data Mining (BIDM) Project · Stage 2 Report: Data Warehouse & Data Extraction (ETL) · 4th Year MIS*

Stage 1 is in `stage1_report.md`. Tags: **[Verified]** confirmed from the real file; **[Assumption]** to be validated; **[Design]** a project decision.

> **What changed in this revision.** The simulated dataset and everything built only for it (data generator, pilot-form file, fictional districts, severity and cost reference files, near-duplicate merging) were removed. The warehouse is now loaded from the **real NYC 311 export** `data/raw/nyc311_erm2-nwe9_2025-01_raw.csv`. The star-schema idea, ETL organization, reject/audit logs, reconciliation, SQL checks and reports were kept; mappings, dimensions and rules were adapted to the 12 real columns. The attribute tables of Section 2.4 live in `docs/data_dictionary.md` and the diagram source of Section 2.5 in `diagrams/star_schema.mmd`.

---

## 2.1 Data Requirements

The real file has 12 columns. All are used; nothing else is required for the KPIs and objectives that the data can support.

| Source column | Business meaning | Warehouse use | Supports |
|---|---|---|---|
| `unique_key` | Request ID | `Fact.Report_ID` | K1, uniqueness |
| `created_date` | When the request was created | `Reported_Time`, `Report_Hour`, `Report_Date_Key` | AO-8, K5 |
| `closed_date` | When the agency closed the request | `Resolved_Time`, `Resolution_Date_Key`, `Resolution_Duration_Hours` | K5, K6, K9, K10 |
| `agency`, `agency_name` | Responsible city agency | `Dim_Department` | K10, AO-6, AO-7 |
| `complaint_type` | Type of problem | `Dim_Issue_Category` (scope filter and category) | K6, AO-2, AO-4 |
| `descriptor` | Sub-type of the problem | `Dim_Issue_Category.Descriptor` | AO-2, AO-4 |
| `borough` | Borough | `Dim_Location.Borough_Name` | K7, AO-1 |
| `incident_zip` | ZIP code | `Dim_Location.Incident_Zip` | AO-1 |
| `latitude`, `longitude` | Location | `Report_Latitude/Longitude`, grid cell | K8, AO-5 |
| `status` | Request status | `Dim_Status` | K2, K3, K4 |

**Fields that do not exist in the data and are therefore not modelled:** severity, repair cost, duplicate/related-report count, free-text description, resolution description.

## 2.2 Data Sources

| # | Source | Type | Use | Suitability |
|---|---|---|---|---|
| 1 | **NYC Open Data — 311 Service Requests from 2010 to Present** (dataset `erm2-nwe9`): https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2010-to-Present/erm2-nwe9 | **[Verified]** real public dataset; the project file is an export of January 2025 supplied by the team | **Only data source.** | High for demand, location, agency, status and resolution time. No severity, cost or duplicate fields. |
| 2 | Reference CSV files in `data/reference/` | **[Design]** team-maintained | Scope map (27 complaint types → 6 FIXORA categories), status groups, borough names | Required; contains no records. |

No simulated data, no municipal data other than the NYC Open Data file, and no other external source is used. OpenStreetMap boundaries were considered but are not needed because the source provides borough and ZIP code.

**Verification of the file** (`reports/source_profile_report.md`): **348,241 records**, 12 columns, 348,241 distinct `unique_key` values (0 duplicates), `created_date` from 2025-01-01 00:00:12 to 2025-01-31 23:59:48, **all 31 days of January present** (625 to 1,536 in-scope or 7,770 to 15,025 total records per day), 0 records outside the period. File SHA-256: `075f08dcea5548430c6943ba8e7fc6929eb3cef5e0fa46bba0f44e809d3a2e67`.

## 2.3 Data Warehouse Architecture

**Recommendation: Star Schema** (unchanged).

| Criterion | Star Schema (chosen) | Snowflake Schema |
|---|---|---|
| Simplicity | One fact table, five flat dimensions | Extra tables and joins (for example ZIP → borough) |
| Analytical performance | Fewer joins | More joins, little storage benefit at 35,000 facts |
| Ease of implementation | Easy for a student team | More keys and load steps |
| SQL / Python / Power BI | Simple SQL; flat tables for Pandas; best fit for Power BI | Works, but is usually flattened anyway |

**Hierarchies** are kept inside the flat dimensions: Date: Year → Quarter → Month → Week/Day; Location: City → Borough → ZIP → Grid cell; Category: Group → Category → Complaint type → Descriptor; Department: Agency; Status: Status group → Status.

## 2.4 Fact and Dimension Tables

Full attribute tables are in **`docs/data_dictionary.md`**, generated from `etl/schema_spec.py` together with the DDL.

| Table | Primary key | Foreign keys / natural key | Role |
|---|---|---|---|
| `Fact_Urban_Issues` | `Issue_Key`; `Report_ID` unique | `Report_Date_Key`, `Resolution_Date_Key` → Dim_Date; `Location_Key`; `Category_Key`; `Status_Key`; `Department_Key` | One row per in-scope 311 request; measures `Issue_Count`, `Resolution_Duration_Hours`, `Is_Recurring` |
| `Dim_Date` | `Date_Key` (YYYYMMDD; 0 = Not Resolved) | | Calendar 2025-2026 (731 rows); two roles |
| `Dim_Location` | `Location_Key` | unique (`Grid_Cell_ID`, `Incident_Zip`, `Borough_Name`) | 17,705 rows; grid cell about 100 m; `UNKNOWN` cell for records without coordinates |
| `Dim_Issue_Category` | `Category_Key` | unique (`Complaint_Type`, `Descriptor`) | 273 rows; 6 categories, 27 complaint types |
| `Dim_Status` | `Status_Key` | unique `Status_Name` | 7 statuses as in the source |
| `Dim_Department` | `Department_Key` | unique `Department_Code` | 4 agencies: DEP, DOT, DPR, DSNY |

### Design changes relative to the first (simulated) version

| Change | Reason |
|---|---|
| `Dim_Severity` removed; severity, cost and duplicate-count measures removed. | The real data has no such fields; they would have to be invented. |
| `Dim_Department` now holds the real **agency**; the "Unassigned" row and department type/description removed. | Every record has an agency; type/description are not in the data. |
| `District` → `Borough`; neighborhood removed; `Incident_Zip` added. | Real geography replaces the fictional districts. |
| `Dim_Issue_Category` built from real `complaint_type` + `descriptor`; category groups assigned by `category_map.csv`. | Real taxonomy: six FIXORA categories instead of five. A traffic-signal and street-sign category was added because the data contains many such requests; "pothole" and "damaged road" were merged into Street / Road Condition because the data records potholes as a descriptor of Street Condition. |
| `Dim_Status` uses the source statuses; `Status_Order` removed. | Workflow order is not in the data. |
| `Is_Recurring` may be NULL; `Report_Latitude/Longitude` may be NULL. | 2,034 in-scope records have no coordinates; they are kept, not discarded. |
| `Dim_Location` natural key includes ZIP and borough. | A grid cell can carry different ZIP/borough values in the source; keeping all three avoids silent merging. |
| `Issue_Description` removed; descriptor lives in `Dim_Issue_Category`. | Source has a short descriptor, not a free-text description. |

## 2.5 Star Schema Diagram

![FIXORA star schema](../diagrams/star_schema.png)

Files: `diagrams/star_schema.mmd` (Mermaid source), `star_schema.png`, `star_schema.pdf` (rendered with Graphviz).

`Fact_Urban_Issues` is at the centre and references five dimensions through six foreign keys; every relationship is one-to-many. `Dim_Date` is connected twice (created date and closed date). In Power BI one relationship is active and the other inactive (`USERELATIONSHIP`). No dimension references another dimension.

## 2.6 Data Granularity

**Grain: one row = one 311 service request (one `unique_key`) that falls in the FIXORA scope.** The source already has one record per request, so no merging is performed.

- Every KPI is counted per request.
- Duplicate or related-report detection is **not** performed: the source has no such field and any rule would be an assumption applied to real records. (The source has 0 duplicate `unique_key` values.)
- One status per request (the latest status in the file); no status history exists in the source.
- Requests that are not Closed keep `Resolved_Time = NULL`, `Resolution_Duration_Hours = NULL`, `Resolution_Date_Key = 0`. They count in K1/K2 but not in K3, K5, K6, K9 or K10(b, c).

The warehouse is fully rebuilt from the cleaned CSV on every run.

## 2.7 ETL Process

Python/Pandas pipeline (`etl/run_etl.py`). The raw file is never modified. Records removed by a rule appear in `data/rejects/reject_log.csv`; corrections and flags appear in `data/rejects/transform_audit_log.csv`; out-of-scope records are summarised by complaint type in `data/rejects/out_of_scope_summary.csv`. Diagram: `diagrams/etl_workflow.png`.

### Extract

`profile_source.py` verifies the file before cleaning (record count, 12 columns, key uniqueness, date coverage of every day of the period, missing values) and writes `reports/source_profile_report.md`. `extract.py` reads all values as text, checks the column list, and adds `Source_Row` and `Source_System`. Reference files: `category_ref`, `category_map`, `status_ref`, `status_map`, `borough_ref`.

### Transform (order of execution)

1. **Standardize text**: trim, collapse spaces, empty → missing.
2. **Unique ID** (Rule 1): mandatory numeric `unique_key`; duplicate keys dropped (0 found).
3. **Scope filter and category mapping** (Rule 2): `complaint_type` must appear in `category_map.csv`. Result: 313,075 out of scope (143 complaint types), **35,166 in scope**. Descriptor empty → "Not specified" (0 cases).
4. **Dates** (Rules 3-4): parse `created_date` and `closed_date` with the single format found in the file; reject unparseable values or a `created_date` outside January 2025 (0 cases).
5. **Coordinates** (Rule 6): both missing → **kept** with `Grid_Cell_ID = UNKNOWN` (2,034 records); only one present, non-numeric, outside the global range, (0,0), or outside the NYC bounding box → rejected (0 cases). Grid cell = coordinates rounded to 3 decimals.
6. **Borough** (Rule 7) and **ZIP** (Rule 8): map to standard borough names (`Unspecified` is a real source value, 43 records); non-5-digit or missing ZIP → "Unknown" (738 records).
7. **Status** (Rule 9): map to the seven source statuses.
8. **Status vs closed date** (Rules 5 and 10): Closed with a closed date earlier than the created date → rejected (**2 records**); `closed_date` present but status not Closed → closed date **ignored** and logged (140 records); Closed with no closed date → kept with NULL duration (0 cases); zero duration (closed = created) → kept and flagged (1,072 records).
9. **Agency** (Rule 11): code and name required (0 failures).
10. **Resolution duration** = `closed_date − created_date` in hours (2 decimals), only for Closed requests.
11. **Outlier flags** (Rule 13): duration above Q3 + 3 × IQR within its category is flagged, never removed (3,013 flagged).
12. **Recurrence**: for known grid cells, `Is_Recurring = 1` if a request of the same FIXORA category at the same grid cell was **closed within the 30 days before** this request was created; otherwise 0; NULL for unknown locations. The window is 30 days because the file spans 31 days.
13. **Helper fields**: `Report_Hour`, date keys, `Issue_Count = 1`.

**Result:** 348,241 raw = 35,164 cleaned + 2 rejected + 0 dropped duplicates + 313,075 out of scope.

### Load

Order: (1) DDL (drop/create tables, keys, constraints, indexes); (2) seed `Dim_Status` and the special `Dim_Date` row 0; (3) `Dim_Date` calendar; (4) `Dim_Location`, `Dim_Issue_Category`, `Dim_Department` from the distinct values in the cleaned data; (5) `Fact_Urban_Issues` with surrogate-key lookups.

**Surrogate keys:** `Location_Key`, `Category_Key`, `Department_Key` and `Issue_Key` are database identities; `Status_Key` is fixed in `status_ref.csv`; `Date_Key` is YYYYMMDD. **Foreign keys:** natural keys are looked up in the dimensions before insert (a missing key rejects the record, Rule 14), the database enforces FOREIGN KEY constraints, and post-load queries confirm zero orphans.

Loaded rows: Dim_Date 731, Dim_Location 17,705, Dim_Issue_Category 273, Dim_Department 4, Dim_Status 7, **Fact_Urban_Issues 35,164**.

## 2.8 Data Quality Rules

| # | Rule | Description | Real example from this data | Method | Records affected |
|---|---|---|---|---|---|
| 1 | Unique request ID | `unique_key` numeric and unique | none found | Drop later duplicates | 0 |
| 2 | Scope and category | `complaint_type` in `category_map.csv` | "Noise - Residential", "HEAT/HOT WATER" are not FIXORA infrastructure | Exclude and summarise | 313,075 excluded |
| 3 | Valid created date and period | Parses; within January 2025 | none invalid | Reject | 0 |
| 4 | Valid closed date | Parses when present | none invalid | Reject | 0 |
| 5 | Logical date order | closed ≥ created for Closed requests | 2 Closed requests whose `closed_date` is before `created_date` (see `reject_log.csv`) | Reject; flag zero duration | 2 rejected; 1,072 flagged |
| 6 | Valid coordinates | Both present, numeric, in range, inside NYC box | 2,034 records with no coordinates | Keep with `UNKNOWN` cell; reject impossible values | 2,034 kept; 0 rejected |
| 7 | Standard borough | Maps to `borough_ref.csv` | `Unspecified` | Map; keep `Unspecified` | 43 |
| 8 | Valid ZIP | 5 digits | empty `incident_zip` | Set "Unknown" | 738 |
| 9 | Valid status | One of the seven source statuses | none unknown | Reject unknown | 0 |
| 10 | Status–closed date consistency | `closed_date` meaningful only if status is Closed | status "Pending" with a `closed_date` | Ignore closed date, log | 140 |
| 11 | Agency validity | Agency code and name present | none missing | Reject | 0 |
| 12 | Missing-values policy | Mandatory: key, created date, category, status, agency. Optional fields stay NULL, never 0 | missing coordinates, ZIP | Keep with NULL/Unknown | see above |
| 13 | Resolution-time outliers | Very long durations flagged | 16,377 hours maximum | Flag, keep | 3,013 |
| 14 | Referential integrity | Every foreign key exists | none broken | Lookup + FK constraint | 0 |
| 15 | Reconciliation | raw = cleaned + rejected + dropped + out of scope | 348,241 = 35,164 + 2 + 0 + 313,075 | Fail the run if unexplained | PASS |

Details: `reports/data_quality_report.md`.

## 2.9 Data Warehouse Implementation

| Technology | Role | Status |
|---|---|---|
| **Python 3 + Pandas/NumPy** | Profiling, extraction, cleaning, loading, reports | Used |
| **SQLite** (standard library) | Warehouse used and tested in this project | **Executed** |
| **PostgreSQL** | Recommended production-style target (`ddl_postgresql.sql`, `--db postgresql`) | **Not executed** (no server available) |
| **CSV files** | Raw source, reference lists, cleaned data, logs | Used |
| **Power BI Desktop** | Future reporting (Stage 6) | Not part of Stage 2 |

## 2.10 Stage 2 Deliverables

| # | Deliverable | File(s) |
|---|---|---|
| 1 | Star schema diagram | `diagrams/star_schema.mmd`, `.png`, `.pdf` |
| 2 | Data dictionary | `docs/data_dictionary.md` |
| 3 | SQL DDL and seed | `database/ddl_postgresql.sql`, `ddl_sqlite.sql`, `seed_static_dimensions.sql` |
| 4 | Real raw dataset | `data/raw/nyc311_erm2-nwe9_2025-01_raw.csv` |
| 5 | Reference files | `data/reference/*.csv` |
| 6 | ETL scripts | `etl/profile_source.py`, `extract.py`, `transform.py`, `load.py`, `run_etl.py`, `README.md` |
| 7 | Cleaned data and warehouse | `data/cleaned/fixora_issues_cleaned.csv`, `database/fixora_dw.sqlite`, `database/fixora_dw_dump.sql` |
| 8 | Reject/audit logs and quality report | `data/rejects/*.csv`, `reports/data_quality_report.md` |
| 9 | KPI validation | `database/kpi_validation_queries.sql`, `integrity_checks.sql`, `reports/kpi_validation_results.md` |
| 10 | Source profile, sufficiency, execution reports; ETL diagram | `reports/source_profile_report.md`, `data_sufficiency_report.md`, `etl_execution_report.md`, `diagrams/etl_workflow.*` |
| 11 | Stage reports | `docs/stage1_report.md`, `docs/stage2_report.md` |

## 2.11 Data Sufficiency (from `reports/data_sufficiency_report.md`)

| Need | Verdict (actual counts) |
|---|---|
| OLAP slice, dice, pivot, drill-down | **Yes.** e.g. Brooklyn 11,723 requests; Category × Borough has 35 of 36 non-empty cells (6 cells under 30 records). |
| OLAP roll-up | **Partly.** Day → week (5 weeks) works; month, quarter and year each have a single member. Location and category roll-ups work. |
| Classification (delayed resolution > 168 h) | **Yes.** 34,366 labelled records, 5,088 delayed (14.8%). |
| Regression / description of resolution time | **Yes**, skewed (median 26.8 h, mean 188.7 h). |
| Clustering, association rules | **Yes** (33,130 records with coordinates in 17,287 grid cells; 35,164 transactions). |
| Open vs closed classification | **Limited**: 797 open (2.3%). |
| Text mining | **No**: only the short descriptor. |
| Trend / seasonality | **Very limited**: one month. |
| Severity, cost, duplicate analysis | **Not possible**: fields do not exist. |

---

# Stage 1 and Stage 2 Consistency Check

### 1. Business objectives ↔ analytical objectives

| Business Objective | Analytical Objective(s) |
|---|---|
| BO-1 Centralize requests | AO-8; all AOs use the central warehouse |
| BO-2 High-demand boroughs/locations | AO-1, AO-5 |
| BO-3 Category demand | AO-2, AO-8 |
| BO-4 Reduce resolution time/backlog | AO-3, AO-6 |
| BO-5 Attention to long/missing resolutions | AO-4 |
| BO-6 Reduce recurring problems | AO-5 |
| BO-7 Agency performance | AO-6 |
| BO-8 Resource allocation | AO-7, AO-8 |

All eight objectives are covered.

### 2. KPIs ↔ warehouse fields

| KPI | Warehouse fields | Prepared by ETL step | Computed result (this run) |
|---|---|---|---|
| K1 Total Reported Issues | `Issue_Count` | 2, 3, 13 | 35,164 |
| K2 Open Issues | `Issue_Count`, `Dim_Status.Is_Open` | 7 | 797 |
| K3 Resolved Issues | `Issue_Count`, `Dim_Status.Is_Resolved` | 7 | 34,366 |
| K4 Resolution Rate | K1, K3 | 7 | 97.73% |
| K5 Avg Resolution Time | `Resolution_Duration_Hours` | 4, 8, 10 | 7.86 days |
| K6 by Category | + `Dim_Issue_Category.Category_Name` | 3, 10 | 6 categories (2.70 to 36.12 days) |
| K7 Issues per Borough | `Dim_Location.Borough_Name` | 6 | Brooklyn 11,723 … |
| K8 Recurring Issue Rate | `Is_Recurring` | 5, 12 | 24.46% of 33,130 |
| K9 Resolved Within 7 Days | `Resolution_Duration_Hours` | 10 | 85.19% |
| K10 Agency Performance | `Dim_Department`, status, duration | 8, 9, 10 | 4 agencies |

All ten KPIs have a query in `database/kpi_validation_queries.sql`; in the last run the results were recomputed independently in pandas from the cleaned CSV and matched (10 of 10 checks), and 11 of 11 integrity checks passed (`reports/kpi_validation_results.md`).

### 3. Tables support the business problem

| Business need | Supported by |
|---|---|
| Recurring problems | `Is_Recurring`, `Dim_Location.Grid_Cell_ID`, `Dim_Issue_Category` |
| Resolution performance | `Resolution_Duration_Hours`, `Dim_Status`, `Dim_Department`, two date roles |
| Demand by place and type | `Dim_Location` (borough, ZIP, cell), `Dim_Issue_Category` |
| Resource allocation | Counts by agency, category, borough |

### 4. ETL prepares data for later stages

- One explicit grain; no double counting.
- Real values standardized; every removed or changed record is logged and reconciles to the raw file.
- Unresolved requests carry NULL, not zero.
- Cleaned records were verified against the raw file (IDs, created dates, agencies, complaint types, statuses, coordinates and closed dates match exactly).

### Decisions for the team

Confirm the infrastructure scope filter (`category_map.csv`), the 7-day reporting threshold (K9/K10), whether `Pending` should count as open, and whether more months should be added to enable trend analysis (the pipeline accepts a different raw file with the same 12 columns; update the period in `etl/config.py`).
