"""Run the complete Stage 2 pipeline on the real NYC 311 file:
profile source -> extract -> transform -> load -> validate -> reports.

Examples
  python etl/run_etl.py                       # SQLite warehouse (default)
  python etl/run_etl.py --db postgresql --pg-url postgresql://user:pass@localhost:5432/fixora
"""
import argparse
import sys
import time

import pandas as pd

import build_schema_artifacts
import config
import extract
import load
import profile_source
import reporting
import transform

steps = []


def timed(name, fn, note=lambda r: ""):
    t0 = time.perf_counter()
    result = fn()
    steps.append((name, time.perf_counter() - t0, note(result)))
    print(f"[{len(steps)}] {name}: {steps[-1][1]:.2f}s {steps[-1][2]}")
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", choices=["sqlite", "postgresql"], default="sqlite")
    ap.add_argument("--pg-url", default=None, help="PostgreSQL connection URL (needs psycopg2)")
    args = ap.parse_args()
    config.ensure_dirs()
    if not config.RAW_FILE.exists():
        raise SystemExit(f"Raw file not found: {config.RAW_FILE}. Place the NYC 311 export there (see README).")

    timed("Build schema artifacts (DDL, seed SQL, data dictionary)", build_schema_artifacts.main)
    source = timed("Profile and verify raw source file", profile_source.profile,
                   lambda i: f"{i['records']:,} records, {i['days_present']}/{i['days_expected']} days, "
                             f"full coverage={'yes' if i['full_coverage'] else 'NO'}")
    if not source["full_coverage"] or source["duplicate_keys"]:
        print("WARNING: source file does not cover the full period or has duplicate keys; see reports/source_profile_report.md")
    raw, refs = timed("Extract", extract.extract, lambda r: f"{len(r[0]):,} raw rows")
    cleaned, reject_log, audit_log, scope, stats = timed(
        "Transform", lambda: transform.transform(raw, refs),
        lambda r: f"{len(r[0]):,} cleaned, {r[4]['out_of_scope_rows']:,} out of scope, {len(r[1]):,} rejected/dropped, {len(r[2]):,} audit entries")
    timed("Write cleaned CSV", lambda: cleaned.to_csv(config.CLEAN_FILE, index=False, date_format="%Y-%m-%d %H:%M:%S"),
          lambda _: config.CLEAN_FILE.name)
    wh, info = timed("Load warehouse (%s)" % args.db, lambda: load.load(args.db, args.pg_url),
                     lambda r: ", ".join(f"{k}={v:,}" for k, v in r[1]["counts"].items()))
    if info["fk_rejects"]:
        reject_log = pd.concat([reject_log, pd.DataFrame(info["fk_rejects"])], ignore_index=True)
    stats["fk_rejects"] = len(info["fk_rejects"])
    reject_log.to_csv(config.REJECT_FILE, index=False)
    audit_log.to_csv(config.AUDIT_FILE, index=False)
    scope.to_csv(config.SCOPE_FILE, index=False)

    integrity = timed("Run integrity checks", lambda: load.run_sql_file(wh, config.DB_DIR / "integrity_checks.sql"))
    results = timed("Run KPI validation queries", lambda: load.run_sql_file(wh, config.DB_DIR / "kpi_validation_queries.sql"),
                    lambda r: f"{len(r)} queries")
    wh.close()
    if args.db == "sqlite":
        timed("Write SQLite dump", load.dump_sqlite, lambda p: p.name)

    clean_csv = load.read_cleaned_csv()
    cross = reporting.pandas_crosscheck(clean_csv, results)
    (config.REPORTS_DIR / "data_quality_report.md").write_text(
        reporting.data_quality_report(stats, reject_log, audit_log, scope, clean_csv), encoding="utf-8")
    (config.REPORTS_DIR / "data_sufficiency_report.md").write_text(
        reporting.sufficiency_report(clean_csv, stats, info["counts"]), encoding="utf-8")
    (config.REPORTS_DIR / "kpi_validation_results.md").write_text(reporting.kpi_report(results, cross, integrity), encoding="utf-8")
    pd.DataFrame([(n, df.to_csv(index=False).strip().replace("\n", " | ")) for n, _, df in results],
                 columns=["kpi_query", "result"]).to_csv(config.REPORTS_DIR / "kpi_validation_results.csv", index=False)

    integ_pass = sum(1 for _, e, df in integrity if e is not None and str(int(df.iloc[0, 0])) == e)
    integ_total = sum(1 for _, e, _ in integrity if e is not None)
    run = {"stats": stats, "steps": steps, "load": info, "backend": args.db, "source": source,
           "command": "python etl/run_etl.py " + " ".join(sys.argv[1:]),
           "integrity_pass": integ_pass, "integrity_total": integ_total,
           "cross_pass": int((cross["Check"] == "PASS").sum()), "cross_total": len(cross),
           "outputs": [config.RAW_FILE, config.CLEAN_FILE, config.REJECT_FILE, config.AUDIT_FILE, config.SCOPE_FILE,
                       config.SQLITE_PATH, config.SQLITE_DUMP] + [config.REPORTS_DIR / f for f in
                       ("source_profile_report.md", "data_quality_report.md", "data_sufficiency_report.md", "kpi_validation_results.md")]}
    (config.REPORTS_DIR / "etl_execution_report.md").write_text(reporting.execution_report(run), encoding="utf-8")
    print(f"\nIntegrity checks passed: {integ_pass}/{integ_total}; SQL-vs-pandas cross-checks passed: {run['cross_pass']}/{run['cross_total']}")
    ok = integ_pass == integ_total and run["cross_pass"] == run["cross_total"] and stats["reconciles"] and not stats["fk_rejects"]
    print("ETL finished OK" if ok else "ETL finished WITH FAILED CHECKS - see reports/")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
