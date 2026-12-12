"""Central configuration for the FIXORA Stage 2 ETL pipeline (real NYC 311 data).

Source: NYC Open Data, "311 Service Requests from 2010 to Present" (dataset id erm2-nwe9),
https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2010-to-Present/erm2-nwe9
The raw file in data/raw is an unmodified export of January 2025 provided by the project team.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw"
DATA_REF = ROOT / "data" / "reference"
DATA_CLEAN = ROOT / "data" / "cleaned"
DATA_REJECTS = ROOT / "data" / "rejects"
DB_DIR = ROOT / "database"
REPORTS_DIR = ROOT / "reports"
DIAGRAMS_DIR = ROOT / "diagrams"
DOCS_DIR = ROOT / "docs"

# ---- Source ------------------------------------------------------------------------
SOURCE_SYSTEM = "NYC_OPEN_DATA_311_erm2-nwe9"
RAW_FILE = DATA_RAW / "nyc311_erm2-nwe9_2025-01_raw.csv"
EXPECTED_PERIOD_START = "2025-01-01 00:00:00"    # requested period: January 2025
EXPECTED_PERIOD_END = "2025-01-31 23:59:59"
RAW_COLUMNS = ["unique_key", "created_date", "closed_date", "agency", "agency_name",
               "complaint_type", "descriptor", "borough", "status", "incident_zip",
               "latitude", "longitude"]

# ---- Business rules (transform.py) ---------------------------------------------------
GRID_DECIMALS = 3                  # grid cell ~ 111 m (latitude) x ~ 84 m (longitude) at NYC latitude
RECURRENCE_WINDOW_DAYS = 30        # the file spans 31 days, so a longer window cannot be observed
CITY_NAME = "New York City"
WEEKEND_DAYS = (5, 6)              # Python weekday(): Saturday, Sunday
UNKNOWN_CELL = "UNKNOWN"           # Grid_Cell_ID used when a record has no coordinates
UNKNOWN_ZIP = "Unknown"
UNKNOWN_DESCRIPTOR = "Not specified"
DURATION_OUTLIER_IQR_MULT = 3.0    # flag (never remove) very long resolution times
DATE_FORMAT = "%Y-%m-%dT%H:%M:%S.%f"   # the only format found in the file
# Approximate bounding box of New York City (general geographic knowledge, used only to detect
# impossible coordinates; every coordinate in the January 2025 file lies inside it)
NYC_LAT_RANGE = (40.45, 40.95)
NYC_LON_RANGE = (-74.30, -73.65)
# Reporting parameter for KPI K9/K10: NOT an official agency target
RESOLUTION_THRESHOLD_HOURS = 168

# ---- Outputs ---------------------------------------------------------------------------
CLEAN_FILE = DATA_CLEAN / "fixora_issues_cleaned.csv"
REJECT_FILE = DATA_REJECTS / "reject_log.csv"
AUDIT_FILE = DATA_REJECTS / "transform_audit_log.csv"
SCOPE_FILE = DATA_REJECTS / "out_of_scope_summary.csv"
SQLITE_PATH = DB_DIR / "fixora_dw.sqlite"
SQLITE_DUMP = DB_DIR / "fixora_dw_dump.sql"


def ensure_dirs():
    for d in (DATA_RAW, DATA_REF, DATA_CLEAN, DATA_REJECTS, DB_DIR, REPORTS_DIR,
              DIAGRAMS_DIR, DOCS_DIR):
        d.mkdir(parents=True, exist_ok=True)
