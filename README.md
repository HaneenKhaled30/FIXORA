# FIXORA — BIDM Project (Stages 1-7)

FIXORA is a prototype urban-issue analysis platform built on real NYC 311 data (January 2025). This repository holds all seven stages:
**Stages 1-2** (business documentation, star-schema warehouse, reproducible ETL), **Stages 3-5** (OLAP, Python analysis, data mining; added below) and,
new in this version, **Stage 6** (interactive dashboards) and **Stage 7** (business insights and recommendations).

## Project status (read this first)

| Stage | Deliverable | Status |
|---|---|---|
| 1-5 | Documentation, warehouse, ETL, OLAP, analysis, data mining | Complete and verified (see "What was actually verified"). Results were not changed. |
| 6a | Streamlit dashboard, seven pages (`dashboard/`) | **Code complete and checked** (data layer 74/74 checks; every page executed against stand-in Streamlit/Plotly modules; HTML/CSS rendered in a browser). **Not yet run in real Streamlit and Plotly**: the first real run and the final visual check have to be done on your Windows computer (`dashboard/README_DASHBOARD.md`). |
| 6b | Power BI build kit (`powerbi/`) | **Kit complete** (data, model, DAX, theme, page specs, validation). **No `.pbix` was created or tested**; it must be built in Power BI Desktop on Windows (`powerbi/README.md`). |
| 7 | Business insights and recommendations (`docs/stage7_report.docx`, `docs/stage7_insights.json`) | **Report and Insights page content produced from the saved results** (12/12 consistency checks, DOCX validated). Marked *draft for review* until you accept it. |

Environment note: the checks above ran on Python 3.12, pandas 3.0.6, NumPy 2.5.4. The dashboard is pinned for Python 3.15.2 with pandas 3.1.0 and NumPy 2.5.5
(`dashboard/requirements.txt`); compatibility of the pinned versions has not been executed yet. Run `python dashboard/tests/verify_data_layer.py` after installing them.
Final verification summary: `docs/FINAL_VERIFICATION_REPORT.md`.

## Project structure

| Folder | Content |
|---|---|
| `docs/` | `stage1_report.md`, `stage2_report.md`, `data_dictionary.md` (generated from the schema spec) |
| `data/raw/` | `nyc311_erm2-nwe9_2025-01_raw.csv` — the real, unmodified source file (348,241 rows, 12 columns) |
| `data/reference/` | `category_ref.csv`, `category_map.csv` (scope: 27 complaint types → 6 categories), `status_ref.csv`, `status_map.csv`, `borough_ref.csv` |
| `data/cleaned/` | `fixora_issues_cleaned.csv` (35,164 cleaned requests) |
| `data/rejects/` | `reject_log.csv`, `transform_audit_log.csv`, `out_of_scope_summary.csv` |
| `database/` | `ddl_postgresql.sql`, `ddl_sqlite.sql`, `seed_static_dimensions.sql`, `kpi_validation_queries.sql`, `integrity_checks.sql`, `fixora_dw.sqlite`, `fixora_dw_dump.sql` |
| `etl/` | `profile_source.py`, `extract.py`, `transform.py`, `load.py`, `run_etl.py`, `requirements.txt`, plus `config.py`, `schema_spec.py`, `build_schema_artifacts.py`, `reporting.py` |
| `diagrams/` | `star_schema.mmd/.png/.pdf`, `etl_workflow.mmd/.png/.pdf`, `build_diagrams.py` |
| `reports/` | `source_profile_report.md`, `data_quality_report.md`, `data_sufficiency_report.md`, `etl_execution_report.md`, `kpi_validation_results.md/.csv` |

`etl/schema_spec.py` is the single definition of the star schema: the DDL files, seed SQL, data dictionary and star-schema diagram are all generated from it, and `load.py` reads it.

## Installation

Python **3.10+** (developed with 3.12). The default pipeline needs only `pandas` and `numpy` plus the standard-library `sqlite3`.

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r etl/requirements.txt  # psycopg2-binary only needed for PostgreSQL
```

Graphviz (`dot`) is only needed to re-render the PNG/PDF diagrams.

## How to run

From the project root:

```bash
python etl/run_etl.py
```

Steps: build schema artifacts → profile and verify the raw file → extract → transform → write cleaned CSV → load the SQLite warehouse → integrity checks → KPI queries → SQLite dump → reports. Exit code 0 only if all integrity checks, the pandas cross-checks and the row reconciliation pass (about 10 seconds).

Run steps separately:

```bash
python etl/build_schema_artifacts.py   # DDL, seed SQL, data dictionary
python etl/profile_source.py           # verifies the raw file, writes reports/source_profile_report.md
python etl/extract.py                  # summary of extracted rows
python etl/transform.py                # prints cleaning counts (writes nothing)
python diagrams/build_diagrams.py      # diagrams (Graphviz needed for PNG/PDF)
```

Inspect the warehouse: `sqlite3 database/fixora_dw.sqlite` and query `Fact_Urban_Issues` with its dimensions. Restore from the dump: `sqlite3 restored.db < database/fixora_dw_dump.sql`.

**Using another month or file:** put a CSV with the same 12 columns in `data/raw/`, then update `RAW_FILE` and the expected period in `etl/config.py`, and run the pipeline.

### PostgreSQL (not executed in this build)

```bash
createdb fixora
python etl/run_etl.py --db postgresql --pg-url postgresql://user:password@localhost:5432/fixora
```

Uses `database/ddl_postgresql.sql` and the same load logic. **This path was not run** (no PostgreSQL server was available); test it and report issues. Create a PostgreSQL backup with `pg_dump`.

## What was actually verified

| Item | Status |
|---|---|
| Source file | 348,241 records; 31 of 31 days of January 2025; 0 duplicate `unique_key`; 0 records outside the period |
| `python etl/run_etl.py` on SQLite | Executed; 11 of 11 integrity checks passed; 10 of 10 SQL-vs-pandas KPI cross-checks passed; row reconciliation passed (348,241 = 35,164 cleaned + 2 rejected + 0 dropped + 313,075 out of scope) |
| Traceability | Every cleaned record found in the raw file; IDs, created dates, agencies, complaint types, statuses, coordinates and closed dates match |
| Re-running | Executed twice; cleaned CSV, logs, SQL files and dump were byte-identical |
| SQLite dump | Restored into an empty database; 35,164 fact rows |
| Diagrams | Rendered with Graphviz and inspected |
| PostgreSQL DDL / `--db postgresql` | **Not executed** |
| Mermaid CLI rendering of `.mmd` | **Not executed** (PNG/PDF come from Graphviz) |

All numbers in `reports/` are produced by the pipeline at run time.

## Design rules (short)

- **Grain:** one row of `Fact_Urban_Issues` = one 311 request (one `unique_key`) in scope. No merging, no duplicate inference.
- **Resolved = status Closed.** Open = Open, Assigned, Pending, In Progress, Started. Resolution time is calculated only for Closed requests.
- **Records without coordinates** (2,034) are kept with `Grid_Cell_ID = UNKNOWN`; they are excluded from recurrence and maps.
- **Recurrence:** same category at the same ~100 m grid cell, closed within the previous 30 days.
- **K9/K10 threshold:** 7 days is a reporting parameter chosen by the team, not an agency target.

## Not available in the data (and therefore not modelled)

Severity, repair cost, duplicate/related-report counts, free-text descriptions. See `reports/data_sufficiency_report.md` for what the data can and cannot support in later stages.

## Known limitations

One month of one city; "Closed" does not prove the problem was fixed; the file states neither its export date nor a time zone; recurrence is limited to a 30-day window inside the month; the infrastructure scope filter is a project decision (`data/reference/category_map.csv`).

## Stages 3-5 (added)

| Stage | Run | Output |
|---|---|---|
| 3 OLAP + architecture (ROLAP) | `python olap/run_olap.py` | `olap/olap_queries.sql` (18 queries), `reports/olap_results.md`, `reports/olap/*.csv`, `docs/stage3_report.md` |
| 4 Python EDA + statistics | `python analysis/stage4_eda.py` | `figures/stage4/`, `reports/stage4/`, `data/mining/mining_features.csv`, `docs/stage4_report.md` |
| 5 Data mining (classification, clustering, association rules) | `python mining/stage5_mining.py` (about 1 minute) | `figures/stage5/`, `reports/stage5/`, `docs/stage5_report.md` |
| Notebooks with executed outputs | `python analysis/build_notebooks.py` | `notebooks/stage4_eda.ipynb`, `notebooks/stage5_mining.ipynb` |

Needs pandas, numpy, scipy, scikit-learn, matplotlib, seaborn. Run Stage 4 before Stage 5 (it writes the feature file). OLAP results were cross-checked against pandas (16 of 16 checks passed). PostgreSQL `ROLLUP` variants are described but not executed.

## Stages 6-7 (added)

* `dashboard/` - Streamlit app (`streamlit run dashboard/app.py`, or `dashboard/run_fixora.ps1` on Windows): Home, Overview, Analysis, Maps, Data Mining, Insights, About. Reads the warehouse and the saved Stage 4/5 results only; nothing is re-trained or re-computed for Stage 4/5. `dashboard/sources.py` ties every view to its source files.
* `powerbi/` - Power BI build kit (CSV exports, model and relationships, DAX for K1-K10, FIXORA theme, five page specifications, validation values).
* `docs/stage7_report.docx` - Stage 7 report (English). `docs/stage7_insights.json` feeds the dashboard Insights page and `powerbi/data/Stage7_*.csv`; all three come from `docs/build_stage7.py`.
* `docs/stage6_report.md` - Stage 6 documentation. `docs/FINAL_VERIFICATION_REPORT.md` - what was tested and what was not.
* Names: the project is called FIXORA throughout. Earlier file names that contained the former name were renamed (Phase 0 report in the delivery notes); original diagrams are kept in `diagrams/original_before_rename/`.
