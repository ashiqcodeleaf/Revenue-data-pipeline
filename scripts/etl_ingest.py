"""
etl_ingest.py
-------------
Step 1 of the ETL pipeline: Ingest raw CSV data and perform initial validation.

This script reads the raw e-commerce CSV, performs basic validation checks,
and outputs diagnostic information. It is designed to be called standalone
or by the Airflow DAG.

Usage:
    python scripts/etl_ingest.py
"""

import os
import sys
import pandas as pd
from datetime import datetime

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE_DIR = os.path.join(os.path.dirname(__file__), "..")
RAW_DATA_PATH = os.path.join(BASE_DIR, "data", "raw", "ecommerce_data.csv")
INGESTED_DATA_PATH = os.path.join(BASE_DIR, "data", "processed", "ingested_data.csv")


def ingest():
    """Load raw CSV data, perform schema validation, and output ingested file."""
    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] ── ETL INGEST STARTED ──")

    # ── 1. Load raw data ──────────────────────────────────────────────────
    if not os.path.exists(RAW_DATA_PATH):
        print(f"✗ Raw data not found at: {RAW_DATA_PATH}")
        print("  Run `python scripts/download_dataset.py` first.")
        sys.exit(1)

    df = pd.read_csv(RAW_DATA_PATH, encoding="ISO-8859-1")
    print(f"✓ Loaded {len(df):,} rows × {len(df.columns)} columns")

    # ── 2. Schema validation ──────────────────────────────────────────────
    expected_cols = [
        "InvoiceNo", "StockCode", "Description",
        "Quantity", "InvoiceDate", "UnitPrice",
        "CustomerID", "Country",
    ]
    missing = set(expected_cols) - set(df.columns)
    if missing:
        print(f"✗ Missing columns: {missing}")
        sys.exit(1)
    print(f"✓ Schema validated — all {len(expected_cols)} expected columns present")

    # ── 3. Data profiling ─────────────────────────────────────────────────
    print("\n── Data Profile ──")
    print(f"  Rows              : {len(df):,}")
    print(f"  Unique invoices   : {df['InvoiceNo'].nunique():,}")
    print(f"  Unique products   : {df['StockCode'].nunique():,}")
    print(f"  Unique customers  : {df['CustomerID'].dropna().nunique():,}")
    print(f"  Countries         : {df['Country'].nunique()}")
    print(f"  Date range        : {df['InvoiceDate'].min()} → {df['InvoiceDate'].max()}")

    null_counts = df.isnull().sum()
    if null_counts.any():
        print("\n── Null Counts ──")
        for col, cnt in null_counts[null_counts > 0].items():
            pct = cnt / len(df) * 100
            print(f"  {col:<20s}: {cnt:>6,} ({pct:.1f}%)")

    # ── 4. Save ingested data ─────────────────────────────────────────────
    os.makedirs(os.path.dirname(INGESTED_DATA_PATH), exist_ok=True)
    df.to_csv(INGESTED_DATA_PATH, index=False)
    print(f"\n✓ Ingested data saved → {os.path.abspath(INGESTED_DATA_PATH)}")
    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] ── ETL INGEST COMPLETE ──\n")

    return INGESTED_DATA_PATH


if __name__ == "__main__":
    ingest()
