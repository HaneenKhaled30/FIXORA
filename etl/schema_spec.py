"""Single source of truth for the FIXORA star schema (Section 2.4 of the Stage 2 report).

DDL scripts, the data dictionary, the Mermaid diagram and the loader all read this file.
Every attribute comes from the real NYC 311 export (erm2-nwe9) or is derived from it.

Column tuple: (name, type, key, nullable, description)
  key: "PK" | "UK" | "FK:<Table>.<Column>" | ""
Table-level "unique_together" lists columns that are jointly unique.
"""

FACT = "Fact_Urban_Issues"

TABLES = {
    "Dim_Date": {
        "kind": "dimension",
        "desc": "Calendar dimension. Role-playing: used for created (report) date and closed (resolution) date. "
                "Date_Key 0 is a special 'Not Resolved' row (Day_Name and Month_Name = 'N/A').",
        "identity": None, "unique_together": None,
        "columns": [
            ("Date_Key", "INT", "PK", False, "Smart key in YYYYMMDD format, e.g. 20250115. 0 = Not Resolved."),
            ("Full_Date", "DATE", "", True, "Calendar date; NULL for the special row."),
            ("Day_Of_Month", "SMALLINT", "", True, "Day of month, 1-31."),
            ("Day_Name", "VARCHAR(10)", "", True, "Monday-Sunday."),
            ("Week_Of_Year", "SMALLINT", "", True, "ISO week number."),
            ("Month_Number", "SMALLINT", "", True, "Month, 1-12."),
            ("Month_Name", "VARCHAR(10)", "", True, "January-December."),
            ("Quarter", "SMALLINT", "", True, "Quarter, 1-4."),
            ("Year", "SMALLINT", "", True, "Calendar year."),
            ("Is_Weekend", "SMALLINT", "", True, "1 for Saturday and Sunday."),
            ("Season", "VARCHAR(10)", "", True, "Meteorological season (Winter = Dec-Feb, Spring = Mar-May, Summer = Jun-Aug, Autumn = Sep-Nov), northern hemisphere."),
        ],
    },
    "Dim_Location": {
        "kind": "dimension",
        "desc": "Grid-cell location (about 100 m) with borough and ZIP code. City > Borough > ZIP > Grid Cell. "
                "Records without coordinates use Grid_Cell_ID = 'UNKNOWN'.",
        "identity": "Location_Key", "unique_together": ["Grid_Cell_ID", "Incident_Zip", "Borough_Name"],
        "columns": [
            ("Location_Key", "INT", "PK", False, "Surrogate key (database-generated identity)."),
            ("Grid_Cell_ID", "VARCHAR(30)", "", False, "Latitude and longitude rounded to 3 decimals joined as text, e.g. 40.753_-73.984; 'UNKNOWN' if the source has no coordinates."),
            ("Cell_Center_Latitude", "DECIMAL(9,6)", "", True, "Latitude of the grid-cell centre; NULL for UNKNOWN."),
            ("Cell_Center_Longitude", "DECIMAL(9,6)", "", True, "Longitude of the grid-cell centre; NULL for UNKNOWN."),
            ("Incident_Zip", "VARCHAR(10)", "", False, "Source incident_zip (5 digits); 'Unknown' if missing."),
            ("Borough_Name", "VARCHAR(20)", "", False, "Borough from the source (Bronx, Brooklyn, Manhattan, Queens, Staten Island, Unspecified)."),
            ("City_Name", "VARCHAR(40)", "", False, "New York City."),
        ],
    },
    "Dim_Issue_Category": {
        "kind": "dimension",
        "desc": "Issue type. Category Group > FIXORA Category > Complaint Type > Descriptor. "
                "One row per distinct (Complaint_Type, Descriptor) found in the in-scope source records.",
        "identity": "Category_Key", "unique_together": ["Complaint_Type", "Descriptor"],
        "columns": [
            ("Category_Key", "INT", "PK", False, "Surrogate key (database-generated identity)."),
            ("Category_Code", "VARCHAR(10)", "", False, "FIXORA category code: ROAD, SIDE, LGHT, SIGN, GARB, DRAN (from data/reference/category_map.csv)."),
            ("Category_Name", "VARCHAR(50)", "", False, "FIXORA category name."),
            ("Category_Group", "VARCHAR(40)", "", False, "Roads & Pavement, Lighting & Signals, Sanitation, Water & Drainage."),
            ("Complaint_Type", "VARCHAR(80)", "", False, "Source complaint_type, unchanged."),
            ("Descriptor", "VARCHAR(100)", "", False, "Source descriptor; 'Not specified' if empty."),
        ],
    },
    "Dim_Status": {
        "kind": "dimension",
        "desc": "Request status exactly as in the source, with open/resolved flags. 'Closed' is treated as resolved.",
        "identity": None, "unique_together": None,
        "columns": [
            ("Status_Key", "INT", "PK", False, "Surrogate key (fixed value from reference file)."),
            ("Status_Name", "VARCHAR(20)", "UK", False, "Open, Assigned, Pending, In Progress, Started, Closed, Unspecified."),
            ("Status_Group", "VARCHAR(10)", "", False, "Open, Resolved or Unknown."),
            ("Is_Open", "SMALLINT", "", False, "1 for every status except Closed and Unspecified (KPI K2)."),
            ("Is_Resolved", "SMALLINT", "", False, "1 for Closed (KPI K3, K5)."),
        ],
    },
    "Dim_Department": {
        "kind": "dimension",
        "desc": "Responsible city agency (the source 'agency' field plays the role of the maintenance department).",
        "identity": "Department_Key", "unique_together": None,
        "columns": [
            ("Department_Key", "INT", "PK", False, "Surrogate key (database-generated identity)."),
            ("Department_Code", "VARCHAR(10)", "UK", False, "Source agency code, e.g. DOT, DSNY, DEP, DPR."),
            ("Department_Name", "VARCHAR(100)", "", False, "Source agency_name."),
        ],
    },
    FACT: {
        "kind": "fact",
        "desc": "Grain: one row = one 311 service request (one unique_key) that falls in the FIXORA scope.",
        "identity": "Issue_Key", "unique_together": None,
        "columns": [
            ("Issue_Key", "INT", "PK", False, "Surrogate key of the fact row (database-generated identity)."),
            ("Report_ID", "VARCHAR(20)", "UK", False, "Source unique_key (degenerate dimension)."),
            ("Report_Date_Key", "INT", "FK:Dim_Date.Date_Key", False, "Date of created_date."),
            ("Resolution_Date_Key", "INT", "FK:Dim_Date.Date_Key", False, "Date of closed_date for Closed requests; 0 if not resolved or no closed_date."),
            ("Location_Key", "INT", "FK:Dim_Location.Location_Key", False, "Grid cell, ZIP and borough."),
            ("Category_Key", "INT", "FK:Dim_Issue_Category.Category_Key", False, "Complaint type and descriptor."),
            ("Status_Key", "INT", "FK:Dim_Status.Status_Key", False, "Source status."),
            ("Department_Key", "INT", "FK:Dim_Department.Department_Key", False, "Source agency."),
            ("Report_Latitude", "DECIMAL(9,6)", "", True, "Source latitude; NULL if missing."),
            ("Report_Longitude", "DECIMAL(9,6)", "", True, "Source longitude; NULL if missing."),
            ("Reported_Time", "TIMESTAMP", "", False, "Source created_date (no time zone is given in the source)."),
            ("Resolved_Time", "TIMESTAMP", "", True, "Source closed_date for Closed requests; NULL otherwise."),
            ("Report_Hour", "SMALLINT", "", False, "Hour of day (0-23) of created_date."),
            ("Issue_Count", "INT", "", False, "Additive measure; always 1 (one row = one request)."),
            ("Resolution_Duration_Hours", "DECIMAL(10,2)", "", True, "closed_date minus created_date in hours; NULL unless the request is Closed with a valid closed_date."),
            ("Is_Recurring", "SMALLINT", "", True, "1 if a request of the same FIXORA category at the same grid cell was closed within the 30 days before this one was created, else 0; NULL if the location is unknown."),
        ],
    },
}

CREATE_ORDER = ["Dim_Date", "Dim_Location", "Dim_Issue_Category", "Dim_Status", "Dim_Department", FACT]
DROP_ORDER = list(reversed(CREATE_ORDER))

FACT_FKS = [(c[0], c[2].split(":")[1].split(".")[0], c[2].split(":")[1].split(".")[1])
            for c in TABLES[FACT]["columns"] if c[2].startswith("FK:")]

# Static dimensions seeded from data/reference/*.csv by seed_static_dimensions.sql.
# Dim_Location, Dim_Issue_Category, Dim_Department and the Dim_Date calendar are built by load.py
# from the cleaned data.
SEED_SOURCES = {"Dim_Status": "status_ref.csv"}


def column_names(table):
    return [c[0] for c in TABLES[table]["columns"]]
