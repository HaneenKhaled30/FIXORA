# Build steps (Power BI Desktop, Windows)

Follow them in order. Nothing here was run in Power BI Desktop; report anything that differs on your version.

## 1. Load the data
1. Home > **Get data > Text/CSV**. Load every file in `powerbi/data/` except `MANIFEST.csv` (or **Get data > Folder** and expand each file).
2. For each query, **name it as the file without `.csv`** (for example `Fact_Urban_Issues`, `Hotspots_DBSCAN`). The DAX and the specs use these names.
3. In Power Query set the data types listed in `DATA_MODEL.md` (dates, decimals, ZIP as text, keys as whole numbers). Empty cells must stay null.
4. File > Options > Current File > Data Load: **turn off "Auto date/time"** (the model has its own `Dim_Date`).
5. Close & Apply. Check row counts against `data/MANIFEST.csv` (Fact 35,164; Dim_Date 731; Dim_Location 17,705; Dim_Issue_Category 273; Dim_Status 7; Dim_Department 4).

## 2. Model
1. Model view: create the relationships of `DATA_MODEL.md` (single direction; make `Resolution_Date_Key` -> `Dim_Date` inactive).
2. Create the three hierarchies; hide technical key columns from the report view (`*_Key`, `Issue_Key`, `Report_ID`).
3. Sort `Dim_Date[Day_Name]` by a weekday number if you add one; otherwise sort visuals manually (Monday ... Sunday).

## 3. Measures
1. Create a table for measures (Home > Enter data, a table named `_Measures`).
2. Paste the measures of `dax/fixora_measures.dax` one by one (`DAX_MEASURES.md` lists them with their SQL origin), then the two calculated columns.
3. Format: counts `#,0`; percentages `0.00` + "%" in the label; days `0.00`.

## 4. Theme and assets
View > Themes > **Browse for themes** > `theme/FIXORA_Theme.json`. Insert `assets/header_band_2560x184.jpg` as the header of each page (image visual, full width),
`assets/fixora_monogram.png` on a cream (#FCF8EF) rounded rectangle at the left of the header.

## 5. Pages
Build the five pages from `PAGE_SPECS.md` (canvas 1280 x 720). Add a Page navigator visual in each header. Add the day slicer
(`Dim_Date[Day_Of_Month]`, filtered to Year 2025 and Month_Number 1 so only days 1-31 appear) and sync it across pages (View > Sync slicers).

## 6. Check
Compare every card with `validation/expected_values.csv` using `VALIDATION.md` (all days, days 1-15, 16-31, 10-20, hotspot filters).
Fix differences before you publish. Save as `FIXORA.pbix`.

## Notes
* **Maps need internet.** Power BI map visuals load their basemap online and have no offline fallback; for an offline copy use the scatter-chart fallback in `PAGE_SPECS.md`.
* The Azure Maps visual may have to be enabled in Options > Preview/Global settings or by your tenant admin; otherwise use the standard Map visual.
* Fonts: Georgia and Segoe UI are installed with Windows; the Streamlit app uses Cormorant Garamond/Inter online, so the two look slightly different.
