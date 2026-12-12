# FIXORA - Power BI Build Kit (Stage 6)

A ready-to-build package for **Microsoft Power BI Desktop (Windows)**. It contains the data, the model definition, the DAX measures,
the FIXORA theme, the page specifications and the checks you need to build the report.

> **Status, stated plainly.** No `.pbix` file was created and nothing in this kit was opened or tested in Power BI. Power BI Desktop was not
> available when the kit was prepared. What *was* checked: the exported CSV files (row counts, SHA-256, foreign keys) and the logic of the
> measures, re-written in pandas, against the dashboard data layer (`validation/kit_data_check.md`). The final `.pbix` has to be built and
> verified on your computer by following `docs/BUILD_STEPS.md` and `docs/VALIDATION.md`.

## What is inside

| Folder / file | Content |
|---|---|
| `data/` | 19 CSV files + `MANIFEST.csv` (rows, columns, SHA-256, origin). Star schema tables exported row for row from `database/fixora_dw.sqlite`; saved Stage 4/5 results copied as they are; two helper tables derived from the warehouse. `Stage7_Insights.csv` and `Stage7_Evidence.csv` are the Stage 7 findings. |
| `dax/fixora_measures.dax` | K1-K10 and the other measures, written to match `database/kpi_validation_queries.sql`. |
| `theme/FIXORA_Theme.json` | Colours, fonts (Georgia, Segoe UI), card style. Import with View > Themes > Browse for themes. |
| `assets/` | Monogram, full logo and a header band image (from the approved Home hero photograph, navy overlay). |
| `docs/` | `BUILD_STEPS.md`, `DATA_MODEL.md`, `DAX_MEASURES.md`, `PAGE_SPECS.md`, `VALIDATION.md`. |
| `validation/` | `expected_values.csv` (what each card must show, with day-range scenarios) and `kit_data_check.md`. |
| `tools/` | `export_powerbi_data.py` (re-creates `data/`) and `verify_kit_data.py` (re-runs the checks). Both need only pandas and numpy, and must be run from the full FIXORA project (they read `database/` and `reports/`); the CSV files in `data/` are all you need to build the report. |
| `assets/star_schema.png` | The warehouse star schema diagram (same as `diagrams/star_schema.png`). |

## Pages (five, as approved in decision D30)

Overview, Analysis, Maps, Data Mining, Insights. The Streamlit app additionally has Home and About; they are not part of the Power BI report.

## Rules kept

Same numbers as the dashboard (nothing re-computed for Stage 4/5), saved DBSCAN hotspots and Stage 5 models only, English labels,
short category names in narrow visuals and full names in tooltips and tables (D25), the two delay shares with their denominators (D20),
median shown next to the average (D8), hotspot filter behaviour as in D28/D29.
