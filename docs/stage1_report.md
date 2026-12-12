# FIXORA — Smart Urban Problem Reporting & Analysis

*Business Intelligence & Data Mining (BIDM) Project · Stage 1 Report · 4th Year MIS*

## Document Conventions

This report covers **Stage 1 (Real Market Problem & Business Context)**. Stage 2 is in `stage2_report.md`. Stages 3–5 (OLAP, Python analysis, data mining) are in `stage3_report.md`, `stage4_report.md` and `stage5_report.md`. Stages 6–7 (dashboards, business insights) are not developed yet.

Tags: **[Verified]** = confirmed from the real data file or a named public resource; **[Assumption]** = working assumption the team must validate; **[Design]** = a project decision.

> **What changed in this revision.** The first version of this project used a simulated dataset. It has been replaced by **real NYC 311 Service Requests** (NYC Open Data dataset `erm2-nwe9`, January 2025, 348,241 records, of which 35,164 fall in FIXORA's infrastructure scope). Because the real data has no severity, repair-cost or duplicate-count fields, everything that depended on them was **removed rather than invented**: the severity dimension, KPI "High-Severity Issue %", KPI "Avg Related Reports", KPI "Repair Cost Variance", and the cost and severity analytical objectives. Severity/cost objectives were replaced by objectives that the real fields support. All numbers below come from the real file (`reports/source_profile_report.md`, `reports/data_quality_report.md`).

---

## 1.1 Project Introduction

**FIXORA** is a proposed smart urban issue reporting and analysis platform. Citizens report public infrastructure problems such as damaged streets, broken streetlights and traffic signals, damaged sidewalks, uncollected or dirty waste conditions, and water, sewer and drainage problems. FIXORA is **not** only a complaint-submission application: its purpose is to turn individual reports into a **structured, analyzable data asset** that supports operational decisions (where and what is failing, which agency is slow) and strategic decisions (where problems recur, where to focus resources).

**Real data basis.** The prototype is built on the public NYC 311 Service Requests dataset, which records requests made by the public to New York City agencies. Each real record contains: request ID (`unique_key`), created date, closed date, agency and agency name, complaint type, descriptor, borough, status, ZIP code and latitude/longitude. FIXORA uses the subset of these requests that concern public infrastructure and street-level city services.

**Urban management context.** City agencies maintain roads, lighting and signals, sanitation and water systems, each with its own workload. Citizen requests are a continuous signal of how infrastructure performs. When they are only handled as individual cases, patterns remain invisible; FIXORA treats them as analytical data.

## 1.2 Real Market Problem

**The problem.** Municipalities and urban maintenance authorities often lack a centralized analytical view that identifies where infrastructure problems concentrate, which problems recur, how quickly agencies resolve them, and where attention is needed.

**Why it matters.** Unresolved defects affect safety (damaged streets, dark streets, faulty signals), public health (waste, standing water) and quality of life; budgets and crews are limited; repeated problems at one place point to root causes; and delays stay invisible without measurement.

**Who is affected.** Citizens; maintenance agencies and departments; municipal managers; urban planners.

**Why analyzing requests improves decisions.** Aggregated, structured requests allow managers to rank boroughs and categories by demand, measure resolution speed by agency and category, and detect locations that generate repeated requests.

| Statement | Status |
|---|---|
| NYC publishes its 311 service requests as open data (dataset `erm2-nwe9`), updated by the city. | **[Verified]** (source of the project file). |
| The January 2025 export used here contains 348,241 requests; all 31 days are present; `unique_key` values are unique. | **[Verified]** from `reports/source_profile_report.md`. |
| 35,164 of those requests (10.1%) concern infrastructure categories in FIXORA scope; 4 agencies (DOT, DSNY, DEP, DPR) handle them. | **[Verified]** from `reports/data_quality_report.md`. |
| Municipalities generally lack integrated analytics over citizen requests. | **[Assumption]**: not tested by this project. |
| Any claim about how NYC agencies use or analyze their own 311 data. | **Not claimed.** |

## 1.3 Problem Statement

> Municipal and urban maintenance authorities receive citizen requests about infrastructure problems but typically handle them as isolated cases rather than as analytical data. As a result, they cannot easily determine which boroughs and issue categories generate the most demand, which locations produce repeated requests, how quickly agencies close requests, or which factors relate to long or missing resolutions. This project designs a data warehouse and analytical foundation for FIXORA, using real NYC 311 service requests as a prototype dataset, to transform citizen requests into structured, decision-ready information for prioritization, performance monitoring and resource allocation.

## 1.4 Business Context

**Proposed operational environment** *(prototype design, not a deployed system)*: a city with several agencies responsible for streets, lighting and signals, sanitation, and water and sewer systems, and a central operations office.

**Workflow and where FIXORA fits** (based on the fields present in the real data):

1. A citizen submits a request (complaint type, descriptor, location) through a 311 channel.
2. The request is routed to the responsible agency (`agency`).
3. The request moves through statuses recorded in the data (Open, Assigned, Pending, In Progress, Started, Closed).
4. When the agency closes the request, a closed date is recorded.
5. **FIXORA BI layer:** requests are extracted, scoped to infrastructure categories, cleaned and loaded into the data warehouse (ETL), where managers and planners analyze demand, performance and recurrence.
6. Findings feed back into maintenance planning.

## 1.5 Stakeholder Identification

| Stakeholder | Role | Needs | Benefit from FIXORA |
|---|---|---|---|
| **Citizens** | Submit requests; indirect beneficiaries | Visible progress, faster fixes | Prioritization and faster resolution informed by data |
| **Municipality / Local Government** | Accountable for service quality and budgets | Evidence of service performance; defensible allocation of resources | Borough and category overviews; resolution-rate and backlog KPIs |
| **Maintenance Departments (agencies)** | Execute repairs and respond to requests | Clear workloads and fair performance measures | Visibility of workload, resolution rate and resolution time per agency |
| **Urban Planning & Management Teams** | Plan preventive maintenance and investment | Locations of repeated problems, patterns by category and time | Recurrence and location analysis to target root causes |
| **FIXORA System Administrators** | Operate the platform and data pipeline | Data quality, controlled reference data, reliable ETL | Defined quality rules, reject and audit logs, repeatable load |

## 1.6 Business Objectives

| ID | Business Objective | Linked KPIs |
|---|---|---|
| **BO-1** | Centralize urban service requests into one consistent, analyzable repository. | K1, K2, K3 |
| **BO-2** | Identify the boroughs and locations with the greatest demand to guide resource deployment. | K1, K7 |
| **BO-3** | Understand which issue categories dominate demand to plan crews and materials. | K1, K6 |
| **BO-4** | Reduce resolution time and clear backlog by monitoring where delays occur. | K2, K4, K5, K6, K9 |
| **BO-5** | Direct attention to categories, agencies and boroughs with long or missing resolutions. | K2, K9, K10 |
| **BO-6** | Reduce recurring problems by identifying locations and categories that repeatedly generate requests. | K8 |
| **BO-7** | Monitor and compare agency (department) performance. | K4, K5, K9, K10 |
| **BO-8** | Support resource allocation using workload data by agency, category and borough. | K1, K7, K10 |

*Replaced from the first version:* "Prioritize maintenance by severity" (no severity data) became BO-5; "Support budget allocation using repair-cost data" (no cost data) became BO-8 based on workload.

## 1.7 Analytical Objectives

| ID | Analytical Question | Serves |
|---|---|---|
| **AO-1** | Which boroughs (and ZIP codes) generate the highest number of requests? | BO-2 |
| **AO-2** | Which issue categories, complaint types and descriptors occur most often, and how does this differ by borough and over the month? | BO-3 |
| **AO-3** | Which categories, agencies and boroughs have the longest resolution times? | BO-4 |
| **AO-4** | Which factors (category, descriptor, agency, borough, hour and weekday of the request) are associated with long resolution times or with requests that remain open? | BO-5 |
| **AO-5** | Which locations and categories show recurring requests? | BO-6, BO-2 |
| **AO-6** | How does performance (resolution rate, resolution time, share closed within 7 days) vary across agencies and boroughs? | BO-7, BO-4 |
| **AO-7** | How is workload distributed across agencies, categories and boroughs? | BO-8 |
| **AO-8** | What daily, weekly and hourly patterns exist in request volume within the month? | BO-1, BO-3, BO-8 |

*Replaced from the first version:* the "factors associated with higher severity" question (AO-4) and the "repair cost" question (AO-7) cannot be answered with the real data; they were rewritten as above. Every business objective is covered by at least one analytical objective.

## 1.8 Key Performance Indicators (KPIs)

All KPIs are calculated from the Stage 2 warehouse (`database/kpi_validation_queries.sql`). Definitions of status: **Resolved = status Closed**; **Open = Open, Assigned, Pending, In Progress or Started**; status `Unspecified` counts in K1 only.

| ID | KPI | Business Meaning | Calculation Formula | Required Data Fields | Business Purpose |
|---|---|---|---|---|---|
| K1 | **Total Reported Issues** | Volume of requests in FIXORA scope | SUM(Issue_Count) | Fact.Issue_Count | Baseline demand |
| K2 | **Open Issues** | Current backlog | SUM(Issue_Count) WHERE Dim_Status.Is_Open = 1 | Issue_Count, Status_Key, Is_Open | Backlog monitoring |
| K3 | **Resolved Issues** | Requests closed by the agency | SUM(Issue_Count) WHERE Dim_Status.Is_Resolved = 1 | Issue_Count, Status_Key, Is_Resolved | Output measure |
| K4 | **Issue Resolution Rate (%)** | Share of requests closed | K3 ÷ K1 × 100 | as K1, K3 | Overall effectiveness |
| K5 | **Average Resolution Time (days)** | Typical time from creation to closure | AVG(Resolution_Duration_Hours) ÷ 24 for Closed requests with a duration | Resolution_Duration_Hours, Is_Resolved | Speed of service |
| K6 | **Avg Resolution Time by Category** | Which issue types take longest | K5 grouped by Dim_Issue_Category.Category_Name | K5 fields + Category_Key, Category_Name | Resource and process planning |
| K7 | **Issues per Borough** | Spatial demand | SUM(Issue_Count) grouped by Dim_Location.Borough_Name | Issue_Count, Location_Key, Borough_Name | Resource deployment |
| K8 | **Recurring Issue Rate (%)** | Share of requests at a place where the same category was closed in the previous 30 days | SUM(Is_Recurring) ÷ COUNT(Is_Recurring) × 100 (known locations only) | Is_Recurring | Preventive maintenance |
| K9 | **Resolved Within 7 Days (%)** | Share of closed requests closed within 168 hours | Closed requests with Resolution_Duration_Hours ≤ 168 ÷ Closed requests with a duration × 100 | Resolution_Duration_Hours, Is_Resolved | Timeliness. The 7-day threshold is a **[Design]** choice for reporting, **not an agency target**. |
| K10 | **Agency (Department) Performance** | Per agency: (a) resolution rate; (b) average resolution time; (c) share closed within 7 days | (a) Closed ÷ requests × 100; (b) as K5; (c) as K9, grouped by Dim_Department | Department_Key, Department_Code, Is_Resolved, Resolution_Duration_Hours | Accountability and workload balancing |

**Removed because the real data does not support them:** High-Severity Issue % (no severity field), Average Related Reports per Issue (no duplicate/related-report field), Repair Cost Variance (no cost fields). Targets for any KPI are intentionally not set.

## 1.9 Project Scope

**In scope**

- Real NYC 311 requests created in **January 2025** (348,241 raw records in the project file), filtered to six infrastructure categories: street/road condition, sidewalk/curb condition, street lights, traffic signals and street signs, waste and sanitation conditions, and water/sewer/drainage (27 complaint types listed in `data/reference/category_map.csv`).
- A star-schema data warehouse and a documented, reproducible ETL pipeline.
- Data structures ready for the later OLAP, Python, mining and Power BI stages.

**Out of scope**

- The other 313,075 requests in the file (noise, parking, housing and other complaint types) — counted and summarised but not loaded.
- A production application, live integration with city systems, real-time streaming, history tracking.
- Severity, repair-cost and duplicate-report analysis (no data).
- Stages 6–7 (dashboards and business insights) are not developed yet; Stages 3–5 are covered in their own reports.

**Assumptions and limitations**

- **[Verified]** The data covers one month of one city; results describe that month only.
- **[Design]** The scope filter (which complaint types count as infrastructure) is a project decision, documented in `category_map.csv` and open to change.
- **[Assumption]** Status `Closed` is treated as resolved; the source does not state whether the problem was actually repaired. `Pending`, `Assigned`, `Started` and `In Progress` are treated as open.
- Recurrence is measured within the same month with a 30-day window, so it understates recurrence for early-January requests.
- 2,034 in-scope requests (5.8%) have no coordinates; they are kept for borough/category/time analysis but excluded from maps, clustering and recurrence.
- The file does not state its export date or time zone; closed dates extend into 2026, so requests that are open in the file may be closed later.
