"""FIXORA dashboard - source registry.

Every KPI, chart, table and result shown in the dashboard is tied to the project files it is built from.
The views call `source_text(<id>)` to print a "Source:" line under each visual, and
`tests/verify_data_layer.py` checks that every file listed here exists.
Paths are relative to the project root (the folder that contains `dashboard/`).
"""
from __future__ import annotations

KPI_SQL = "database/kpi_validation_queries.sql"
WAREHOUSE = "database/fixora_dw.sqlite"
FEATURES = "data/mining/mining_features.csv"

SOURCES: dict[str, dict] = {
    "kpis": {
        "title": "Indicators K1-K10",
        "files": [KPI_SQL, WAREHOUSE, "reports/kpi_validation_results.md"],
        "note": "Stage 1 KPI definitions, executed on the Stage 2 star schema (warehouse). "
                "Median resolution time is computed from the Stage 4 feature table.",
    },
    "daily_curves": {
        "title": "Daily curves (KPI tiles)",
        "files": [FEATURES],
        "note": "Daily values by request creation date, from the Stage 4 feature table (one row per request).",
    },
    "category_distribution": {
        "title": "Requests by category",
        "files": [WAREHOUSE, "reports/stage4/eda_console_output.txt"],
        "note": "Counts from the warehouse; shares match the Stage 4 EDA output.",
    },
    "borough_distribution": {
        "title": "Requests by borough (K7)",
        "files": [KPI_SQL, WAREHOUSE],
        "note": "K7 query on the warehouse.",
    },
    "agency_comparison": {
        "title": "Agency comparison (K10)",
        "files": [KPI_SQL, WAREHOUSE, "reports/stage4/resolution_by_department_code.csv"],
        "note": "K10 query on the warehouse; delay shares match the Stage 4 table.",
    },
    "time_patterns": {
        "title": "Time patterns",
        "files": [FEATURES, "reports/stage4/eda_console_output.txt", "figures/stage4/02_time_patterns.png"],
        "note": "No table of hourly or weekday counts was saved in Stage 4; they are aggregated here from the "
                "Stage 4 feature table and checked against the Stage 4 console output (peak hour, weekday averages).",
    },
    "duration_distribution": {
        "title": "Resolution time distribution",
        "files": [FEATURES, "reports/stage4/eda_console_output.txt", "figures/stage4/03_resolution_time_distribution.png"],
        "note": "Closed requests only; thresholds checked against the Stage 4 console output.",
    },
    "delay_analysis": {
        "title": "Delay by category, agency and borough",
        "files": ["reports/stage4/resolution_by_category_name.csv",
                  "reports/stage4/resolution_by_department_code.csv",
                  "reports/stage4/resolution_by_borough_name.csv",
                  FEATURES,
                  "figures/stage4/04_resolution_by_category_agency_borough.png"],
        "note": "Full-month tables are the saved Stage 4 files; day-filtered views use the same definitions "
                "on the feature table. The 7-day threshold is a team choice, not an official target.",
    },
    "recurrence": {
        "title": "Recurrence analysis",
        "files": [FEATURES, "reports/stage4/eda_console_output.txt", "figures/stage4/07_open_and_recurring.png"],
        "note": "Recurring = a request of the same category at the same grid cell (about 100 m) was closed in the 30 days before it (known locations only).",
    },
    "statistical_tests": {
        "title": "Statistical tests",
        "files": ["reports/stage4/statistical_tests.csv"],
        "note": "Saved Stage 4 results, shown as they were produced (no re-computation).",
    },
    "olap": {
        "title": "OLAP tools (Slice, Dice, Roll-up, Drill-down, Pivot)",
        "files": [FEATURES, "olap/olap_queries.sql", "reports/olap/OLAP_00_apex_all_measures.csv"],
        "note": "Same measures as the Stage 3 OLAP queries (requests, closed, resolution %, average days). "
                "The tools are checked against the saved OLAP result files.",
    },
    "map_heatmap": {
        "title": "Request density map",
        "files": [FEATURES],
        "note": "Requests with coordinates only (33,130 for the full month).",
    },
    "map_hotspots": {
        "title": "DBSCAN hotspots",
        "files": ["reports/stage5/spatial_hotspots_dbscan.csv", "figures/stage5/03_dbscan_hotspots.png"],
        "note": "Saved Stage 5 result (DBSCAN: 150 m, minimum 25 requests). Not re-run.",
    },
    "dm_models": {
        "title": "Model comparison",
        "files": ["reports/stage5/classification_model_comparison.csv",
                  "reports/stage5/classification_robustness.csv",
                  "figures/stage5/01_classification_evaluation.png"],
        "note": "Saved Stage 5 results. Models were not re-trained.",
    },
    "dm_importance": {
        "title": "Feature importance",
        "files": ["reports/stage5/classification_permutation_importance.csv",
                  "figures/stage5/02_classification_feature_importance.png"],
        "note": "Permutation importance (drop in test ROC-AUC), saved in Stage 5.",
    },
    "dm_risk": {
        "title": "Delay-risk segments",
        "files": ["reports/stage5/delay_risk_segments.csv"],
        "note": "Category x borough segments, saved in Stage 5.",
    },
    "dm_rules": {
        "title": "Association rules",
        "files": ["reports/stage5/association_rules_strong.csv",
                  "reports/stage5/association_rules_all_target_rules.csv",
                  "figures/stage5/05_association_rules.png"],
        "note": "Saved Stage 5 rules. Rule support is measured over all 35,164 requests.",
    },
    "insights": {
        "title": "Business insights",
        "files": ["docs/stage7_report.docx"],
        "note": "Each insight cites its own source files in the Stage 7 report.",
    },
    "about": {
        "title": "About FIXORA",
        "files": ["docs/stage1_report.md", "docs/stage2_report.md", "docs/data_dictionary.md"],
        "note": "Project documentation.",
    },
}


def source_text(source_id: str) -> str:
    """One-line source description for a visual."""
    s = SOURCES[source_id]
    return "Source: " + "; ".join(f"`{f}`" for f in s["files"]) + (f" - {s['note']}" if s.get("note") else "")
