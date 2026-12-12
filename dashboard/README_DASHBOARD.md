# FIXORA interactive dashboard (Stage 6)

Seven pages built with Streamlit and Plotly: Home, Overview, Analysis, Maps, Data Mining, Insights, About.
Everything is read from the project's own files (warehouse, Stage 4/5 results). Nothing is re-trained or re-computed
for the Stage 4/5 results, and no file of the project is modified.

## Run (Windows, PowerShell)

```powershell
cd <path>\fixora_bidm_project
.\dashboard\run_fixora.ps1
```

The script creates `.venv-fixora`, installs the pinned versions (`dashboard/requirements.txt`) with `--only-binary :all:`,
runs `pip check`, and starts the app at http://localhost:8501.
If PowerShell blocks the script: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, then run it again.

Manual alternative:

```powershell
python -m venv .venv-fixora
.\.venv-fixora\Scripts\Activate.ps1
pip install --only-binary :all: -r dashboard\requirements.txt
pip check
streamlit run dashboard\app.py
```

## Check the data layer (no Streamlit needed)

```powershell
python dashboard\tests\verify_data_layer.py
```

Writes `dashboard/tests/verification_results.md`; every check compares the dashboard's numbers with the saved results.

## Folder map

| Path | Content |
|---|---|
| `app.py` | entry point: theme, sidebar, navigation |
| `views/` | the seven pages |
| `fixora_data.py` | read-only data layer (warehouse SQL + saved results) |
| `fixora_charts.py`, `fixora_html.py`, `fixora_ui.py` | charts, identity (CSS/HTML), Streamlit helpers |
| `sources.py` | which project files each view comes from |
| `assets/` | logos, favicon, original SVG illustrations (`hero_fallback/`, `hero_skyline.svg`, `about_footer_city.svg`); photographs go in `assets/hero/` (see the README there) |
| `fixora_about.py` | components of the About page |
| `.streamlit/config.toml` | theme and server settings |

## Notes

* Fonts (Cormorant Garamond, Inter) load from Google Fonts when online; Georgia and Segoe UI are used otherwise.
* The map uses online tiles when the computer is online and a plain background otherwise (choice in the Maps page).

## First-run checklist (needs your Windows computer)

The app was prepared without Streamlit and Plotly, so the first run is the real test. Please check:

1. `pip check` reports no broken requirements; `python dashboard\tests\verify_data_layer.py` ends with "74 of 74 checks passed" (it now records pandas/NumPy versions in `dashboard/tests/verification_results.md`).
2. The app opens; the sidebar shows the monogram and seven items; the current page is highlighted in gold.
3. Home: hero with the four photographs, four KPI tiles (35,164 / 97.73% / 7.86 Days with "Median: 1.1 days" / 24.46%), donut, density map, Explore cards that open the other pages.
4. Overview: "Open (K2) 797", "Not closed 798 (Includes 1 Unspecified)", delay 14.8% (5,088 / 34,366) and 14.5% (5,088 / 35,164); changing the day slider updates all figures.
5. Analysis: the six tabs and the five OLAP operations. Maps: heatmap + hotspot markers, the filters, the hotspot details, Auto/Online/Offline basemap.
6. Data Mining: five tabs. Insights: 17 insights and the R1-R8 table. About: logo, objectives, limitations, footer.
7. Any chart that does not draw: note the page and the message in the terminal; if Plotly 7 rejects a call, try Plotly 6.7.0 (decision D31).
