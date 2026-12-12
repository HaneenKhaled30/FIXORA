"""LOAD step: build the data warehouse from the cleaned CSV (Section 2.7, Load).

Loading order (dimensions before facts):
  1. DDL (drop + create tables, keys, constraints, indexes)
  2. Static dimension Dim_Status + special Dim_Date row  (database/seed_static_dimensions.sql)
  3. Dim_Date             (generated calendar)
  4. Dim_Location, Dim_Issue_Category, Dim_Department  (distinct values found in the cleaned data)
  5. Fact_Urban_Issues    (surrogate-key lookup, orphan check, bulk insert)

Backends
  sqlite      (default, Python standard library, TESTED in this project)
  postgresql  (needs psycopg2 and a connection URL; same SQL, see README)

Run standalone:  python etl/load.py [--db sqlite|postgresql] [--pg-url URL]
"""
import argparse
import re
import sqlite3

import pandas as pd

import config
import schema_spec as S


# ----------------------------------------------------------------------------- database access
class Warehouse:
    def __init__(self, backend="sqlite", pg_url=None):
        self.backend = backend
        if backend == "sqlite":
            config.DB_DIR.mkdir(parents=True, exist_ok=True)
            self.conn = sqlite3.connect(config.SQLITE_PATH)
            self.conn.execute("PRAGMA foreign_keys = ON")
            self.ph, self.ddl = "?", config.DB_DIR / "ddl_sqlite.sql"
        elif backend == "postgresql":
            try:
                import psycopg2
            except ImportError as e:
                raise SystemExit("PostgreSQL backend needs psycopg2: pip install psycopg2-binary") from e
            if not pg_url:
                raise SystemExit("PostgreSQL backend needs --pg-url postgresql://user:pass@host:5432/dbname")
            self.conn = psycopg2.connect(pg_url)
            self.ph, self.ddl = "%s", config.DB_DIR / "ddl_postgresql.sql"
        else:
            raise ValueError(backend)

    def run_script(self, path):
        text = "\n".join(l for l in path.read_text(encoding="utf-8").splitlines()
                         if not l.strip().startswith("--"))
        cur = self.conn.cursor()
        for stmt in (s.strip() for s in text.split(";")):
            if stmt:
                cur.execute(stmt)
        self.conn.commit()

    def insert_many(self, table, df):
        cols = list(df.columns)
        sql = f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join([self.ph] * len(cols))})"
        data = df.astype(object).where(df.notna(), None)
        rows = [tuple(r) for r in data.itertuples(index=False, name=None)]
        cur = self.conn.cursor()
        cur.executemany(sql, rows)
        self.conn.commit()
        return len(rows)

    def query_df(self, sql):
        cur = self.conn.cursor()
        cur.execute(sql)
        cols = [d[0].lower() for d in cur.description]
        return pd.DataFrame(cur.fetchall(), columns=cols)

    def close(self):
        self.conn.close()


# ----------------------------------------------------------------------------- dimension builders
def build_dim_date(clean):
    dates = pd.concat([clean["Reported_Time"], clean["Resolved_Time"]]).dropna()
    cal = pd.date_range(f"{dates.min().year}-01-01", f"{dates.max().year}-12-31", freq="D")
    season = {12: "Winter", 1: "Winter", 2: "Winter", 3: "Spring", 4: "Spring", 5: "Spring",
              6: "Summer", 7: "Summer", 8: "Summer", 9: "Autumn", 10: "Autumn", 11: "Autumn"}
    return pd.DataFrame({
        "Date_Key": cal.strftime("%Y%m%d").astype(int),
        "Full_Date": cal.strftime("%Y-%m-%d"),
        "Day_Of_Month": cal.day, "Day_Name": cal.day_name(),
        "Week_Of_Year": cal.isocalendar().week.astype(int).values,
        "Month_Number": cal.month, "Month_Name": cal.month_name(), "Quarter": cal.quarter,
        "Year": cal.year,
        "Is_Weekend": [int(d.weekday() in config.WEEKEND_DAYS) for d in cal],
        "Season": [season[m] for m in cal.month],
    })


def build_dim_location(clean):
    keys = ["Grid_Cell_ID", "Incident_Zip", "Borough_Name"]
    loc = (clean.groupby(keys, sort=True)
           .agg(Cell_Center_Latitude=("Cell_Center_Latitude", "first"),
                Cell_Center_Longitude=("Cell_Center_Longitude", "first")).reset_index())
    loc["City_Name"] = config.CITY_NAME
    return loc[S.column_names("Dim_Location")[1:]]


def build_dim_category(clean):
    cols = ["Category_Code", "Category_Name", "Category_Group", "Complaint_Type", "Descriptor"]
    return clean[cols].drop_duplicates().sort_values(["Category_Code", "Complaint_Type", "Descriptor"])[cols]


def build_dim_department(clean):
    dep = clean[["Department_Code", "Department_Name"]].drop_duplicates().sort_values("Department_Code")
    if dep["Department_Code"].duplicated().any():
        raise ValueError("An agency code maps to more than one agency name in the source")
    return dep


# ----------------------------------------------------------------------------- fact builder
def read_cleaned_csv():
    return pd.read_csv(config.CLEAN_FILE, parse_dates=["Reported_Time", "Resolved_Time"],
                       dtype={"Report_ID": str, "Incident_Zip": str, "Grid_Cell_ID": str, "Descriptor": str,
                              "Complaint_Type": str, "Department_Code": str, "Status_Name": str,
                              "Borough_Name": str, "Is_Recurring": "Int64"},
                       keep_default_na=False, na_values=[""])


def build_fact(wh, clean):
    """Look up surrogate keys through the natural keys; rows with a missing key are rejected (rule 14)."""
    lookups = [("Category_Key", "Dim_Issue_Category", ["Complaint_Type", "Descriptor"]),
               ("Department_Key", "Dim_Department", ["Department_Code"]),
               ("Status_Key", "Dim_Status", ["Status_Name"]),
               ("Location_Key", "Dim_Location", ["Grid_Cell_ID", "Incident_Zip", "Borough_Name"])]
    df = clean.copy()
    for key, dim, nat in lookups:
        k = wh.query_df(f"SELECT {key}, {', '.join(nat)} FROM {dim}")
        k.columns = [key] + nat
        df = df.merge(k, on=nat, how="left")
    key_cols = [l[0] for l in lookups]
    bad = df[key_cols].isna().any(axis=1)
    rejects = [{"Report_ID": r.Report_ID, "Source_System": r.Source_System, "Source_Row": None,
                "Rule_ID": 14, "Rule_Name": "Referential integrity", "Action": "REJECTED",
                "Detail": "No matching dimension row for a natural key"} for r in df[bad].itertuples()]
    df = df[~bad].copy()
    for k in key_cols:
        df[k] = df[k].astype(int)
    for col in ("Reported_Time", "Resolved_Time"):
        df[col] = df[col].dt.strftime("%Y-%m-%d %H:%M:%S")
    fact_cols = [c for c in S.column_names(S.FACT) if c != "Issue_Key"]
    return df[fact_cols], rejects


# ----------------------------------------------------------------------------- main load
def load(backend="sqlite", pg_url=None, clean=None):
    clean = read_cleaned_csv() if clean is None else clean
    wh = Warehouse(backend, pg_url)
    counts = {}
    wh.run_script(wh.ddl)
    wh.run_script(config.DB_DIR / "seed_static_dimensions.sql")
    counts["Dim_Date"] = wh.insert_many("Dim_Date", build_dim_date(clean)) + 1       # + special row 0
    counts["Dim_Location"] = wh.insert_many("Dim_Location", build_dim_location(clean))
    counts["Dim_Issue_Category"] = wh.insert_many("Dim_Issue_Category", build_dim_category(clean))
    counts["Dim_Department"] = wh.insert_many("Dim_Department", build_dim_department(clean))
    counts["Dim_Status"] = int(wh.query_df("SELECT COUNT(*) AS n FROM Dim_Status").n[0])
    fact, rejects = build_fact(wh, clean)
    counts[S.FACT] = wh.insert_many(S.FACT, fact)
    return wh, {"counts": counts, "fk_rejects": rejects}


def run_sql_file(wh, path):
    """Execute '-- NAME:' blocks of a SQL file; return list of (name, expect, DataFrame)."""
    blocks = re.split(r"^-- NAME:\s*(\S+)\s*$", path.read_text(encoding="utf-8"), flags=re.M)[1:]
    out = []
    for name, body in zip(blocks[0::2], blocks[1::2]):
        m = re.search(r"^-- EXPECT:\s*(\S+)", body, flags=re.M)
        sql = "\n".join(l for l in body.splitlines() if not l.strip().startswith("--")).strip().rstrip(";")
        out.append((name, m.group(1) if m else None, wh.query_df(sql)))
    return out


def dump_sqlite(path=None):
    path = path or config.SQLITE_DUMP
    conn = sqlite3.connect(config.SQLITE_PATH)
    with open(path, "w", encoding="utf-8") as f:
        f.write("-- SQLite dump of the FIXORA data warehouse (created with sqlite3 iterdump).\n"
                "-- Restore: sqlite3 new.db < fixora_dw_dump.sql\n"
                "-- For PostgreSQL use pg_dump on your own server (see README).\n")
        for line in conn.iterdump():
            f.write(line + "\n")
    conn.close()
    return path


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Load data/cleaned/fixora_issues_cleaned.csv into the warehouse")
    ap.add_argument("--db", choices=["sqlite", "postgresql"], default="sqlite")
    ap.add_argument("--pg-url", default=None)
    a = ap.parse_args()
    wh, info = load(a.db, a.pg_url)
    print("Loaded:", info["counts"], "| FK rejects:", len(info["fk_rejects"]))
    wh.close()
