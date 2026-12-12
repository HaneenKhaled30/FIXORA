# FIXORA - final verification report

Run: 2026-12-10 13:00   |   Python 3.12.3

**13 of 13 checks passed.**

| # | Check | Result | Detail |
|---|---|---|---|
| 1 | Dashboard data layer vs saved Stage 1-5 results | PASS | 74 of 74 checks passed |
| 2 | All dashboard pages executed against stand-in modules (25 cases) | PASS | ALL PAGES RAN |
| 3 | Stage 7 report, Insights page content and Power BI tables agree | PASS | 12 of 12 checks passed |
| 4 | Power BI kit: exported files, foreign keys, measure logic | PASS | 20 of 20 checks passed; expected_values.csv rows: 119 |
| 5 | Seven page files exist in dashboard/views | PASS |  |
| 6 | app.py registers the seven pages in the navigation | PASS |  |
| 7 | All 22 files the dashboard needs exist | PASS | [] |
| 8 | Home uses the four real photographs (no SVG slot in use) | PASS |  |
| 9 | About footer illustration present, hash recorded at final packaging (detects later changes) | PASS | reference hash file present |
| 10 | requirements.txt pins streamlit, plotly, pandas, numpy exactly | PASS |  |
| 11 | Every file named in the source registry exists (including docs/stage7_report.docx) | PASS | [] |
| 12 | Stage 7 Word report exists | PASS |  |
| 13 | Stage 1-5 data and database files are byte-identical to the originals (66 of 102 files identical; the others are text files changed only by the approved rename, README, and the approved new diagrams) | PASS | ['database/cityfix_dw_dump.sql', 'database/ddl_postgresql.sql', 'database/ddl_sqlite.sql', 'database/integrity_checks.sql', 'database/kpi_validation_queries.sql'] |

## Environment used for these checks versus the pinned runtime

These checks ran on Python 3.12, pandas 3.0.6 and NumPy 2.5.4. `dashboard/requirements.txt` pins pandas 3.1.0, NumPy 2.5.5, Streamlit 1.67.0 and Plotly 7.2.0 for Python 3.15.2. Compatibility of the pinned versions with this code has been checked in documentation only; it has not been executed. Run `python docs/run_all_checks.py` again after installing the pinned requirements.

## Not tested (and why)

| Not tested | Why | What to do on your Windows computer |
|---|---|---|
| The dashboard inside real Streamlit 1.67 and Plotly 7.2 (page rendering, sidebar styling, widgets, every chart, the maps) | Streamlit and Plotly are not installed in the environment where the project was prepared and there is no internet | Run `dashboard\run_fixora.ps1`, open every page and use the checklist in `dashboard/README_DASHBOARD.md` |
| Installation of the pinned requirements on Python 3.15.2 / Windows | Same | `pip install --only-binary :all: -r dashboard\requirements.txt`, then `pip check` |
| Plotly 7 map styles and the online/offline basemap switch | Same | Maps page; if Plotly 7 rejects something, test Plotly 6.7.0 as agreed (D31) |
| Fonts from Google Fonts | No internet | Open the app online; offline it uses Georgia and Segoe UI |
| The Power BI report (`.pbix`), DAX execution, relationships, theme, page layouts, map visuals | Power BI Desktop is not available (Windows only) | Follow `powerbi/docs/BUILD_STEPS.md`, then `VALIDATION.md` |
| The data layer on the pinned pandas/NumPy versions | Different versions were installed here | `python dashboard\tests\verify_data_layer.py` after installing |
| Opening the Word report in Microsoft Word | Word is not available; the file was validated structurally and rendered with LibreOffice (17 pages) | Open `docs/stage7_report.docx` and check the cover and tables |
| Stage 4 and 5 scripts and notebooks | Not re-run, by decision (results are kept as saved) | Nothing |

