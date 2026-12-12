# Page specifications (canvas 1280 x 720, 16:9)

Common to every page: header band (`header_band_2560x184.jpg`, y 0-92) with the monogram on a cream rounded square at the left, the page title in Georgia
(white, 28 pt) and the badge **January 2025** at the right (rounded rectangle, navy fill, gold text); a **Page navigator** visual (five pages) under the header;
the day slicer `Dim_Date[Day_Of_Month]` (type *Between*, visual filter Year = 2025 and Month_Number = 1, title **"Days in January 2025"**) synced across pages.
Visual style comes from the theme (white cards, 14 px radius, Georgia titles). Narrow visuals use `Category_Short_Names[Short_Name]` on the axis and show the full
`Category_Name` in the tooltip (D25). Source line (text box, 9 pt, grey) under every visual, as in the dashboard.

## Page 1 - Overview
| Visual | Fields | Notes |
|---|---|---|
| Cards (row of 10) | K1 Total Reported Issues; K2 Open Issues (title "Open (K2)"); Not Closed Issues (subtitle = Not Closed Label); K3 Resolved Issues; K4 Resolution Rate %; K5 Avg Resolution Days with a second card Median Label (D8); K8 Recurring Rate %; K9 Resolved Within 7 Days %; Delayed % Among Closed Requests (subtitle "5,088 / 34,366"); Delayed % Among All Requests (subtitle "5,088 / 35,164") | D8, D20. Optional: replace K1, K4, K5, K8 by the **KPI** visual with `Dim_Date[Day_Of_Month]` as trend axis and the title suffix "Daily - January 2025" (D7; no target, no arrows) |
| Clustered bar | Axis `Short_Name`; value K1 | requests by category; legend colours = data colours of the theme |
| Clustered bar | Axis `Dim_Location[Borough_Name]`; value K1; tooltip K7 | K7 |
| Clustered bar | Axis `Short_Name`; value K5 Avg Resolution Days | K6 |
| Clustered bar | Axis `Dim_Department[Department_Code]`; value K1 | requests by agency |
| 3 column charts | Axis `Department_Code`; values K4 / K5 / K9 % | agency comparison |
| Table | `Department_Code`, `Department_Name`, K1, K3, K4, K5, K9 | K10 |

## Page 2 - Analysis (six sections; use bookmarks + buttons, or six pages if you prefer)
| Section | Visuals |
|---|---|
| Time patterns | Column chart: `Fact[Report_Hour]` x K1 (highlight the maximum, 14:00 = 3,033). Column chart: `Dim_Date[Day_Name]` x average requests per day (measure `AVERAGEX ( VALUES ( Dim_Date[Date_Key] ), [K1 Total Reported Issues] )` filtered by Day_Name). Line chart: `Day_Of_Month` x K1 |
| Resolution time | Column chart of bands (create a calculated column `Duration Band` on the fact table: <1 h, 1-24 h, 1-7 d, 7-30 d, 30-90 d, >90 d) x K6 Resolved With Duration; cards: median, same-minute closures (`Resolution_Duration_Hours = 0`), over 7 / 30 / 90 days |
| Delay | Bar charts of Delayed % Among Closed Requests by category, agency, borough; by `Hour Band` and by `Day_Name`; matrix category x borough with K5 (median variant: measure `MEDIAN`) or the delayed % |
| Recurrence | Bars of K8 Recurring Rate % by category and by borough; share still open: `DIVIDE ( [K2 Open Issues], [K1 Total Reported Issues] )` by category |
| Statistical tests | Table `Stage4_Statistical_Tests` (saved result, no relationship) + the warning text about high-cardinality variables |
| OLAP tools | Matrix with the three hierarchies (drill up / down = roll-up / drill-down), rows/columns swapped for pivot, slicers for slice and dice. Values: K1, K3, K4, K5 (requests, closed, resolution %, average days) |

## Page 3 - Maps
| Visual | Fields | Notes |
|---|---|---|
| Slicers | `Category_Short_Names[Category_Name]`, `Borough_List[Borough_Name]`, `Dim_Location[Incident_Zip]`, day slicer | category and borough also filter the hotspots through the relationships; **days and ZIP filter the request map only** (D28, D29) |
| Map 1 - request density | Azure Maps (heat map layer) or the standard Map: Latitude `Fact[Report_Latitude]`, Longitude `Fact[Report_Longitude]` (Don't summarize) | 33,130 located requests (full month) |
| Map 2 - hotspots | Map (bubble): Latitude `Hotspots_DBSCAN[lat]`, Longitude `[lon]`, Size `requests`, Tooltips `main_category`, `requests`, `pct_recurring`, `borough` | 68 saved DBSCAN hotspots; selecting one filters the detail cards |
| Cards | Number of Requests = `requests`; Primary Issue Category = `main_category`; Recurrence Percentage = `pct_recurring` | for the selected hotspot (D27) |
| Table | all hotspot columns | |
| Text boxes | "DBSCAN settings: 150 m radius, at least 25 requests (saved Stage 5 result, not re-computed)"; "5.8% of requests have no coordinates and are not shown" (use Missing Coordinates %); "Hotspot properties are the full January 2025 results; days and ZIP filter the request map only." | D27, D28, D29 |
| **Offline fallback** | Scatter chart X `Report_Longitude`, Y `Report_Latitude` (same filters) | Power BI maps need internet; the scatter works offline but has no basemap |

## Page 4 - Data Mining (saved Stage 5 results)
| Visual | Fields |
|---|---|
| Clustered column | `Model_Comparison[Model]` x `Test ROC-AUC`, `Test PR-AUC` ; table of the same file ; table `Model_Robustness` |
| Bar | `Feature_Importance[feature]` x `auc_drop` |
| Bar + table | `Risk_Segments`: category - borough x `pct_delayed` (Top N 15), table with `closed_n` |
| Table + bar | `Hotspots_DBSCAN` (largest hotspots by `requests`) |
| Scatter + table | `Rules_Strong` (support x confidence, size = lift); a button/bookmark switches to `Rules_All_Target` (185 rules) |
| Text | "Saved Stage 5 results; models were not re-trained." Base rates in the rules: delayed 14.5%, recurring 23.0%. |

## Page 5 - Insights (Stage 7)
| Visual | Fields |
|---|---|
| Slicer | `Stage7_Insights[Tag]` (Verified / Interpretation) and `Stage7_Insights[Group]` |
| Table or cards | `Insight_ID`, `Title`, `Tag`, `Finding`, `Recommendation`, `Limitation` |
| Table | `Stage7_Evidence[Evidence]`, `[Source]` (filtered by the selected insight through the relationship) |
| Text | "[Verified] = a number read directly from the saved project files. [Interpretation] = our reading of those numbers." |
