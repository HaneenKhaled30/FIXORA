"""EXTRACT step: read the real NYC 311 export and the reference tables.

* Reads every value as text (no automatic type conversion), so that all cleaning
  decisions are made explicitly in transform.py.
* Verifies that the file has exactly the expected 12 columns.

Run standalone for a quick summary:  python etl/extract.py
"""
import pandas as pd

import config


def _read_text_csv(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8", low_memory=False)


def extract_reports():
    """Return the raw 311 records (all rows, all text) with traceability columns."""
    raw = _read_text_csv(config.RAW_FILE)
    missing = [c for c in config.RAW_COLUMNS if c not in raw.columns]
    extra = [c for c in raw.columns if c not in config.RAW_COLUMNS]
    if missing or extra:
        raise ValueError(f"{config.RAW_FILE.name}: unexpected columns. missing={missing} extra={extra}")
    raw = raw[config.RAW_COLUMNS].copy()
    raw.insert(0, "Source_Row", range(1, len(raw) + 1))     # 1-based data row number in the raw file
    raw["Source_System"] = config.SOURCE_SYSTEM
    return raw


def extract_reference():
    names = ["category_ref", "category_map", "status_ref", "status_map", "borough_ref"]
    return {n: _read_text_csv(config.DATA_REF / f"{n}.csv") for n in names}


def extract():
    return extract_reports(), extract_reference()


if __name__ == "__main__":
    raw, refs = extract()
    print(f"Extracted {len(raw):,} raw rows from {config.RAW_FILE.name}")
    print("Reference tables:", ", ".join(f"{k}({len(v)})" for k, v in refs.items()))
