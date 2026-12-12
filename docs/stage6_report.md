# Stage 6 - Interactive dashboards

Stage 6 turns the results of Stages 1-5 into two dashboards: a Streamlit + Plotly application (`dashboard/`) and a Power BI build kit (`powerbi/`).
Both show the numbers already validated in the earlier stages; neither re-trains a model, re-runs DBSCAN or changes a saved result.

## 1. Streamlit application

Start: `streamlit run dashboard/app.py` (Windows: `dashboard\run_fixora.ps1`). Pages: Home, Overview, Analysis, Maps, Data Mining, Insights, About.

| Module | Role |
|---|---|
| `app.py` | page configuration, theme, custom sidebar, navigation, top badge |
| `views/*.py` | the seven pages |
| `fixora_data.py` | read-only data layer: runs the original K1-K10 SQL on an in-memory copy of the warehouse (the file is opened read-only), reads the saved Stage 4/5 files and the Stage 4 feature table |
| `fixora_charts.py` | Plotly 7 figures (map traces `Densitymap` / `Scattermap`, no Mapbox) |
| `fixora_html.py`, `fixora_about.py`, `fixora_ui.py` | FIXORA identity (CSS/HTML), About components, Streamlit helpers |
| `sources.py` | which project files every view is built from (shown under each visual) |
| `assets/` | logos, favicon, four real hero photographs (`assets/hero/`), illustrations used as fallbacks and for the About footer |

## 2. What each view is built from

| View | Files | Note |
|---|---|---|
| Indicators K1-K10 | `database/kpi_validation_queries.sql`, `database/fixora_dw.sqlite`, `reports/kpi_validation_results.md` | Stage 1 KPI definitions, executed on the Stage 2 star schema (warehouse). Median resolution time is computed from the Stage 4 feature table. |
| Daily curves (KPI tiles) | `data/mining/mining_features.csv` | Daily values by request creation date, from the Stage 4 feature table (one row per request). |
| Requests by category | `database/fixora_dw.sqlite`, `reports/stage4/eda_console_output.txt` | Counts from the warehouse; shares match the Stage 4 EDA output. |
| Requests by borough (K7) | `database/kpi_validation_queries.sql`, `database/fixora_dw.sqlite` | K7 query on the warehouse. |
| Agency comparison (K10) | `database/kpi_validation_queries.sql`, `database/fixora_dw.sqlite`, `reports/stage4/resolution_by_department_code.csv` | K10 query on the warehouse; delay shares match the Stage 4 table. |
| Time patterns | `data/mining/mining_features.csv`, `reports/stage4/eda_console_output.txt`, `figures/stage4/02_time_patterns.png` | No table of hourly or weekday counts was saved in Stage 4; they are aggregated here from the Stage 4 feature table and checked against the Stage 4 console output (peak hour, weekday averages). |
| Resolution time distribution | `data/mining/mining_features.csv`, `reports/stage4/eda_console_output.txt`, `figures/stage4/03_resolution_time_distribution.png` | Closed requests only; thresholds checked against the Stage 4 console output. |
| Delay by category, agency and borough | `reports/stage4/resolution_by_category_name.csv`, `reports/stage4/resolution_by_department_code.csv`, `reports/stage4/resolution_by_borough_name.csv`, `data/mining/mining_features.csv`, `figures/stage4/04_resolution_by_category_agency_borough.png` | Full-month tables are the saved Stage 4 files; day-filtered views use the same definitions on the feature table. The 7-day threshold is a team choice, not an official target. |
| Recurrence analysis | `data/mining/mining_features.csv`, `reports/stage4/eda_console_output.txt`, `figures/stage4/07_open_and_recurring.png` | Recurring = a request of the same category at the same grid cell (about 100 m) was closed in the 30 days before it (known locations only). |
| Statistical tests | `reports/stage4/statistical_tests.csv` | Saved Stage 4 results, shown as they were produced (no re-computation). |
| OLAP tools (Slice, Dice, Roll-up, Drill-down, Pivot) | `data/mining/mining_features.csv`, `olap/olap_queries.sql`, `reports/olap/OLAP_00_apex_all_measures.csv` | Same measures as the Stage 3 OLAP queries (requests, closed, resolution %, average days). The tools are checked against the saved OLAP result files. |
| Request density map | `data/mining/mining_features.csv` | Requests with coordinates only (33,130 for the full month). |
| DBSCAN hotspots | `reports/stage5/spatial_hotspots_dbscan.csv`, `figures/stage5/03_dbscan_hotspots.png` | Saved Stage 5 result (DBSCAN: 150 m, minimum 25 requests). Not re-run. |
| Model comparison | `reports/stage5/classification_model_comparison.csv`, `reports/stage5/classification_robustness.csv`, `figures/stage5/01_classification_evaluation.png` | Saved Stage 5 results. Models were not re-trained. |
| Feature importance | `reports/stage5/classification_permutation_importance.csv`, `figures/stage5/02_classification_feature_importance.png` | Permutation importance (drop in test ROC-AUC), saved in Stage 5. |
| Delay-risk segments | `reports/stage5/delay_risk_segments.csv` | Category x borough segments, saved in Stage 5. |
| Association rules | `reports/stage5/association_rules_strong.csv`, `reports/stage5/association_rules_all_target_rules.csv`, `figures/stage5/05_association_rules.png` | Saved Stage 5 rules. Rule support is measured over all 35,164 requests. |
| Business insights | `docs/stage7_report.docx` | Each insight cites its own source files in the Stage 7 report. |
| About FIXORA | `docs/stage1_report.md`, `docs/stage2_report.md`, `docs/data_dictionary.md` | Project documentation. |

## 3. Decisions implemented

D1-D3 identity; D4 favicon; D5 sidebar logo; D6 hero image slots (now the four supplied photographs); D7 daily KPI curves; D8 median beside the average;
D9 online/offline basemap; D10 day filter and January 2025 badge; D11 Power BI build kit; D12/D31 environment and versions; D13/D14 Stage 7 in English; D15 English interface;
D16-D18 rename to FIXORA; D19 Data Mining from saved results only; D20 two delay shares, 797 open and 798 not closed; D21-D23 and D32 About (objectives, limitations, footer, logo);
D24 Home texts; D25 short category names; D26 page content split; D27-D29 map filters and hotspot behaviour.

## 4. Environment

Pinned in `dashboard/requirements.txt`: Streamlit 1.67.0, Plotly 7.2.0, pandas 3.1.0, NumPy 2.5.5 (PyArrow and Pillow within the ranges that publish Python 3.15 wheels).
Runtime: Python 3.15.2 on Windows (reported by the project owner). Checks were run on Python 3.12 with pandas 3.0.6 and NumPy 2.5.4, so the pinned versions have not been executed with this code;
`dashboard/tests/verify_data_layer.py` records the versions it ran with and states whether they match the pins.

## 5. Verification

See `docs/FINAL_VERIFICATION_REPORT.md` (what passed, what was not tested and why) and `dashboard/tests/verification_results.md` (74 data-layer checks against the saved Stage 1-5 results).

## 6. Technical choices

Built-in navigation hidden and replaced by styled `st.page_link` items; day filter remembered between pages; charts use `theme=None` so the FIXORA palette is not overridden;
daily KPI curves appear only if every day has at least 30 records and at least seven days are selected; time patterns, duration bands and recurrence tables were not saved as CSV in Stage 4,
so they are aggregated from the saved Stage 4 feature table and checked against the Stage 4 console output; the Analysis page carries a note that the daily recurrence rate rises through January
mainly because of the 30-day look-back (Stage 7, I-12).
