# Stage 7 consistency check

Run: 2026-12-10 13:00
Result: **12 of 12 checks passed**

| # | Check | Result |
|---|---|---|
| 1 | Insight ids are unique and grouped exactly once | PASS |
| 2 | Every insight has a tag [Verified] or [Interpretation], a finding, a recommendation, a limitation and at least one evidence line | PASS |
| 3 | All 18 source files cited by the insights exist in the project | PASS |
| 4 | Recommendations R1-R8 only refer to existing insight ids | PASS |
| 5 | Payload (Word report) and Insights JSON hold the same insights | PASS |
| 6 | Approved figures present: 797 open, 798 not closed, 14.8% (5,088 / 34,366), 14.5% (5,088 / 35,164) | PASS |
| 7 | Power BI Stage7_Insights.csv equals the JSON (ids, titles, tags, findings) | PASS |
| 8 | Power BI Stage7_Evidence.csv has every evidence line | PASS |
| 9 | Recommendations R1-R8 are identical in the JSON (Insights page), the Word payload and Power BI | PASS |
| 10 | The Word report contains every insight (title, finding, all evidence sources) | PASS |
| 11 | The Word report contains the recommendations table (R1-R8) and the traceability appendix | PASS |
| 12 | The Word report has the approved logo on the cover and four saved figures | PASS |
