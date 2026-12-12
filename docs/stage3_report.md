# FIXORA: Smart Urban Problem Reporting & Analysis

*Business Intelligence & Data Mining (BIDM) Project · Stage 3 Report: OLAP Operations & Server Architecture · 4th Year MIS*

Stages 1 and 2 are in `stage1_report.md` and `stage2_report.md`. Tags: **[Verified]** = produced by a query or script in this repository; **[Design]** = a project decision; **[Assumption]** = to be validated.

> **Execution status.** The OLAP queries were **executed on SQLite** (`database/fixora_dw.sqlite`) and cross-checked with pandas. **ROLAP on PostgreSQL is the design decision for production, but it was not tested**: no PostgreSQL server was available (same as Stage 2). The PostgreSQL `ROLLUP` form is shown as a design option only.

All numbers below come from `reports/olap_results.md`, which `olap/run_olap.py` generates by running `olap/olap_queries.sql` against `database/fixora_dw.sqlite` (35,164 real NYC 311 requests, January 2025, FIXORA scope). Every query result was cross-checked against an independent pandas computation on the cleaned CSV: **16 of 16 checks passed**.

---

## 3.1 The OLAP cube on top of the star schema

The warehouse of Stage 2 already is a cube in relational form: one fact table and six dimensions.

| Cube element | In the FIXORA warehouse |
|---|---|
| Fact (grain) | `Fact_Urban_Issues`: one row = one 311 request in scope (35,164 rows) |
| Measures | Requests (`Issue_Count`), Closed (`Dim_Status.Is_Resolved`), Resolution Rate %, Avg Resolution Days, % Closed within 7 days, Recurring Rate % |
| Dimensions | Date (role-playing: created/closed), Location, Issue Category, Department, Status |
| Hierarchies | **Location:** City > Borough (6) > ZIP (197) > Grid cell (17,287). **Category:** Group (4) > Category (6) > Complaint type (27) > Descriptor (273). **Time:** Day (31) > ISO week (5) > Month (1) > Year (1). **Department:** 4 agencies (flat). |

Restriction on roll-up: Month, Quarter and Year each have only one member (January 2025), so the only useful time roll-up is Day to Week.

## 3.2 The five OLAP operations

Each operation below is one or more queries in `olap/olap_queries.sql`. The query name is given so it can be found in the results file.

### 3.2.1 Slice: fix one dimension member

| Query | Definition | Result |
|---|---|---|
| `OLAP_01a` | Borough = Brooklyn, shown by category | Brooklyn has 11,723 requests. Waste & Sanitation is largest (3,761, 3.16 days); **Street Light is slowest (658 requests, 31.83 days)**. |
| `OLAP_01b` | Category = Street Light Condition, shown by borough | Queens 788, Brooklyn 658, Bronx 535, Manhattan 396, Staten Island 198, Unspecified 12. **Manhattan averages 59.33 days, Staten Island 18.70 days; Bronx has the lowest closure rate (82.99%).** |
| `OLAP_01c` | Weekend created date, shown by category | Waste & Sanitation (2,490) and Water/Sewer (1,460) dominate weekend demand. |

Business use: a borough manager sees only their own borough (BO-2); an agency sees only its own category (BO-7).

### 3.2.2 Dice: restrict several dimensions at once

| Query | Definition | Result |
|---|---|---|
| `OLAP_02a` | Category in {Road, Sidewalk} AND Borough in {Brooklyn, Queens} AND created 1 to 15 Jan | 2,931 requests (matches the count in `data_sufficiency_report.md`). Road: Brooklyn 830, Queens 1,127 (about 3 days). **Sidewalk: Brooklyn 534, Queens 440 (about 22 days).** |
| `OLAP_02b` | Agency in {DOT, DSNY} AND Borough in {Manhattan, Bronx} AND weekday only | DOT Bronx 1,645 (14.10 days), DOT Manhattan 2,169 (11.16), DSNY Bronx 1,156 (3.57), DSNY Manhattan 1,369 (2.31). **DOT is 3 to 5 times slower than DSNY in the same borough**, but DOT also handles slower categories (lights, sidewalks), so this is a category-mix effect as much as an agency effect. |

### 3.2.3 Roll-up: aggregate up a hierarchy

| Query | Hierarchy | Result |
|---|---|---|
| `OLAP_03a` | ZIP > Borough > City | Brooklyn 11,723 · Queens 10,555 · Manhattan 5,038 · Bronx 4,665 · Staten Island 3,140 · Unspecified 43 = **City 35,164** (7.86 days). Bronx has the highest average among the five named boroughs (8.85 days), Manhattan the lowest (6.87). |
| `OLAP_03b` | Category > Group > All | Groups: Sanitation 10,575 (2.81 days), Roads & Pavement 8,463 (8.94), Water & Drainage 8,156 (5.46), Lighting & Signals 7,970 (16.08). Every level sums to 35,164. |
| `OLAP_03c` | Day > ISO week | W1 4,498 (5 days) · W2 8,346 · W3 8,521 · W4 6,822 · W5 6,977 (5 days). In requests **per day**: 900, 1,192, 1,217, 975, 1,395. |

SQLite has no `ROLLUP`; the levels are built with `UNION ALL`. The PostgreSQL form is `GROUP BY ROLLUP (Borough_Name, Incident_Zip)`. **[Not executed]**: no PostgreSQL server was available, as in Stage 2.

### 3.2.4 Drill-down: go down a hierarchy

Category path, following the slowest member at each step (`OLAP_04a` to `04d`):

| Level | Member | Requests | Avg days |
|---|---|---|---|
| Group | **Lighting & Signals** (slowest of 4) | 7,970 | 16.08 |
| Category | **Street Light Condition** (slowest of 2) | 2,587 | 36.12 |
| Complaint type | Street Light Condition (only member) | 2,587 | 36.12 |
| Descriptor | Street Light Out | 1,907 | 33.47 |
| Descriptor | Multiple Street Lights Out | 73 | 57.95 |
| Descriptor | Lamppost Knocked Down | 64 | 96.95 |
| Descriptor | Lamppost Damaged | 39 | 102.29 |

Location path for the busiest borough (`OLAP_04e`, `04f`): Brooklyn > ZIP **11220** (644 requests, the largest) > grid cells; the busiest cell (40.636, -74.026) has 19 requests. Descriptors with few requests (for example 39 or 64) give unstable averages and should be read as indicative only.

### 3.2.5 Pivot: rotate the axes

`OLAP_05a`, Category x Borough (requests):

| Category | Bronx | Brooklyn | Manhattan | Queens | Staten Island | Unspec. | Total |
|---|---|---|---|---|---|---|---|
| Waste & Sanitation | 1,533 | 3,761 | 1,764 | 2,474 | 1,040 | 3 | 10,575 |
| Water, Sewer & Drainage | 1,092 | 2,722 | 699 | 2,896 | 746 | 1 | 8,156 |
| Street / Road | 561 | 1,507 | 940 | 2,033 | 703 | 8 | 5,752 |
| Traffic Signals & Signs | 701 | 2,040 | 839 | 1,517 | 267 | 19 | 5,383 |
| Sidewalk / Curb | 243 | 1,035 | 400 | 847 | 186 | 0 | 2,711 |
| Street Light | 535 | 658 | 396 | 788 | 198 | 12 | 2,587 |

`OLAP_05b` shows the same pivot with average resolution days. The slowest cells are **Street Light in Manhattan (59.33 days)** and **Sidewalk in Staten Island (73.22 days)**; the Sidewalk cell is based on only 186 requests, and DPR's slow tree-and-sidewalk program is about 43% of the closed ones there (see Stage 4), so treat it with care. `OLAP_05c` pivots Agency x Weekday: DOT and DEP peak on Thursday (3,166 and 1,822), DSNY peaks on Friday (2,188).

## 3.3 OLAP server architecture

### Decision

**[Design] FIXORA uses ROLAP** (Relational OLAP): the star schema stays in a relational database, and every OLAP operation is a SQL query over the fact and dimension tables. The engine used and tested in this project is SQLite (`database/fixora_dw.sqlite`, 9 MB). The proposed production target is PostgreSQL (`database/ddl_postgresql.sql`); **it was never executed or tested here**, so the architecture decision is justified by design, and only the SQLite implementation is verified.

### Comparison and justification

| Architecture | How it works | Fit for FIXORA |
|---|---|---|
| **ROLAP** (chosen) | Data and aggregates stay in relational tables; OLAP operations are translated into SQL joins and GROUP BY. | The warehouse **is** already a relational star schema (Stage 2), so no extra storage layer or data copy is needed. The two largest dimensions (`Dim_Location` 17,705 rows, `Dim_Issue_Category` 273 rows) are high-cardinality, which suits relational storage. New months of NYC 311 data load into the same tables with the existing ETL. Standard SQL runs on SQLite and PostgreSQL, and Power BI (Stage 6) can read the same tables directly. |
| MOLAP | Data is pre-aggregated into a multidimensional array (cube) in a dedicated server. | Fast reads, but needs a separate cube engine and a cube rebuild after every load. The FIXORA hierarchies are deep (descriptor level has 273 members, grid cell level 17,287), so the cube would be very sparse: the Category x Borough pivot alone already has 6 of 36 cells with fewer than 30 requests. No benefit at this data size. |
| HOLAP | Aggregates in a cube, detail rows in the relational database. | Combines both costs. It would make sense only if the data grew so large that the top levels needed pre-computation while detail stayed relational. Not needed now. |
| Specialized SQL | Relational engine with OLAP extensions (`ROLLUP`, `CUBE`, `GROUPING SETS`, window functions). | This is an **enhancement of ROLAP**, not an alternative for FIXORA: PostgreSQL offers it and would replace the `UNION ALL` roll-up queries with one `GROUP BY ROLLUP`. SQLite does not have it, which is why the roll-up queries here use `UNION ALL`. |

### Evidence at the current scale **[Verified]**

All 18 OLAP queries run on the 35,164-row warehouse in **0.32 seconds in total** (slowest single query: 48 ms; SQLite, one machine). This shows ROLAP is more than adequate for the prototype. It does **not** prove how the design behaves at full-city, multi-year volumes; that is untested.

### Scaling path **[Assumption, untested]**

If FIXORA later loads many months or years of NYC 311 (the raw January file alone has 348,241 requests), the same ROLAP design can be extended without changing the model by (1) moving to PostgreSQL, (2) using the existing indexes on the six fact foreign keys (already in the DDL), and (3) adding summary tables or materialized views for the most used roll-ups (Borough x Category x Week). That last step would make the design behave like HOLAP for the top levels, so the decision can be revisited if volumes require it.

### Connection with later stages

- **Stage 4/5 (Python):** pandas reads the same star schema (`pd.read_sql`) or the cleaned CSV.
- **Stage 6 (Power BI):** connects to the star schema. The dimensions and hierarchies defined here (Location, Category, Time) are the ones to model in Power BI. The Power BI connection itself is Stage 6 and is not built here.

## 3.4 Limitations

- One month of one city: Month, Quarter and Year roll-ups are single-member, and no seasonal comparison is possible.
- Average resolution time includes 1,072 closed requests whose recorded duration is exactly 0 hours (see Stage 4); the KPI definition of Stage 1 counts them, so this report does too.
- Pivot cells with small counts (Staten Island Sidewalk 186; Unspecified borough 43 in total) give unstable averages.
- PostgreSQL variants (`ROLLUP`) were not executed.

## 3.5 Files of this stage

| File | Content |
|---|---|
| `olap/olap_queries.sql` | 18 named OLAP queries (slice, dice, roll-up, drill-down, pivot) |
| `olap/run_olap.py` | Runs the queries, writes CSVs and the results report, performs 16 pandas cross-checks |
| `reports/olap_results.md` | All result tables and the cross-check |
| `reports/olap/*.csv` | One CSV per query |
