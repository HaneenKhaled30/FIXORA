# Validation: compare the report with the expected numbers

`validation/expected_values.csv` has one row per scenario, measure and member. It was computed twice and the two agree (see `validation/kit_data_check.md`):
by the dashboard data layer (verified against the saved Stage 1-5 results) and by the measure logic re-written in pandas on the exported CSV files.

## Procedure
1. **All days.** Put the day slicer on 1-31. Compare the ten Overview cards with the rows `scenario = All days`:
   K1 35,164 - K2 797 - Not closed 798 (1 Unspecified) - K3 34,366 - K4 97.73 - K5 7.86 - median 1.1 days - K8 24.46 - K9 85.19 - delayed among closed 14.8% (5,088 / 34,366) - delayed among all 14.5% (5,088 / 35,164).
2. **By member.** K5 by category (K6), K1 by borough (K7), K10 columns by agency: rows with a `member`.
3. **Day filter.** Set the slicer to 1-15, 16-31 and 10-20 and compare the cards with the rows of the same scenario (a mismatch usually means the slicer is not on `Dim_Date` or the relationship is inactive).
4. **Maps.** Located requests 33,130 and Missing Coordinates 5.8%; hotspot count 68; with Category = Street Light Condition and/or Borough = Brooklyn compare with the hotspot scenarios; the day and ZIP slicers must not change the hotspot count.
5. **Saved tables.** Row counts of the result tables equal `MANIFEST.csv` (model comparison 5, risk segments 30, strong rules 22, all target rules 185, hotspots 68).
6. Record the result (pass/difference) next to each line; send me any difference with the measure name and the scenario.

## What was and was not tested
* Tested here: files and hashes, foreign keys, blank handling, and the logic of every measure in pandas for four day ranges.
* **Not tested: DAX execution, relationships, the theme, the page layouts, the map visuals** (Power BI Desktop was not available).
