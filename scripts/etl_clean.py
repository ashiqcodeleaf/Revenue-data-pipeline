"""
etl_clean.py
------------
Step 2 of the ETL pipeline: Clean and transform ingested data.

Cleaning steps:
  1. Remove cancelled/returned orders (InvoiceNo starting with 'C')
  2. Remove rows with negative Quantity or UnitPrice
  3. Parse InvoiceDate to proper datetime
  4. Handle missing CustomerIDs (fill with -1 sentinel)
  5. Remove duplicates
  6. Add derived columns: TotalAmount, InvoiceMonth, InvoiceYear, DayOfWeek, Hour

Usage:
    python scripts/etl_clean.py
"""

import os
import sys
import pandas as pd
from datetime import datetime

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE_DIR = os.path.join(os.path.dirname(__file__), "..")
INGESTED_DATA_PATH = os.path.join(BASE_DIR, "data", "processed", "ingested_data.csv")
CLEANED_DATA_PATH = os.path.join(BASE_DIR, "data", "processed", "cleaned_data.csv")


def clean():
    """Clean and transform the ingested data."""
    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] ── ETL CLEAN STARTED ──")

    # ── 1. Load ingested data ─────────────────────────────────────────────
    if not os.path.exists(INGESTED_DATA_PATH):
        print(f"✗ Ingested data not found at: {INGESTED_DATA_PATH}")
        print("  Run `python scripts/etl_ingest.py` first.")
        sys.exit(1)

    df = pd.read_csv(INGESTED_DATA_PATH, encoding="utf-8")
    initial_rows = len(df)
    print(f"✓ Loaded {initial_rows:,} rows")

    # ── 2. Remove cancelled orders ───────────────────────────────────────
    cancelled_mask = df["InvoiceNo"].astype(str).str.startswith("C")
    num_cancelled = cancelled_mask.sum()
    df = df[~cancelled_mask].copy()
    print(f"  Removed {num_cancelled:,} cancelled order rows")

    # ── 3. Remove invalid quantities and prices ──────────────────────────
    neg_qty = (df["Quantity"] <= 0).sum()
    neg_price = (df["UnitPrice"] <= 0).sum()
    df = df[(df["Quantity"] > 0) & (df["UnitPrice"] > 0)].copy()
    print(f"  Removed {neg_qty:,} rows with Quantity ≤ 0")
    print(f"  Removed {neg_price:,} rows with UnitPrice ≤ 0")

    # ── 4. Parse dates ───────────────────────────────────────────────────
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], format="mixed", dayfirst=False)
    print(f"  Parsed InvoiceDate → datetime64")

    # ── 5. Handle missing CustomerIDs ────────────────────────────────────
    missing_cust = df["CustomerID"].isna().sum()
    df["CustomerID"] = df["CustomerID"].fillna(-1).astype(int)
    print(f"  Filled {missing_cust:,} missing CustomerIDs with sentinel -1")

    # ── 6. Remove duplicates ─────────────────────────────────────────────
    dupes = df.duplicated().sum()
    df = df.drop_duplicates().reset_index(drop=True)
    print(f"  Removed {dupes:,} duplicate rows")

    # ── 7. Add derived columns ───────────────────────────────────────────
    df["TotalAmount"] = (df["Quantity"] * df["UnitPrice"]).round(2)
    df["InvoiceMonth"] = df["InvoiceDate"].dt.to_period("M").astype(str)
    df["InvoiceYear"] = df["InvoiceDate"].dt.year
    df["DayOfWeek"] = df["InvoiceDate"].dt.day_name()
    df["Hour"] = df["InvoiceDate"].dt.hour
    print(f"  Added derived columns: TotalAmount, InvoiceMonth, InvoiceYear, DayOfWeek, Hour")

    # ── 8. Save cleaned data ─────────────────────────────────────────────
    os.makedirs(os.path.dirname(CLEANED_DATA_PATH), exist_ok=True)
    df.to_csv(CLEANED_DATA_PATH, index=False)

    removed = initial_rows - len(df)
    print(f"\n── Summary ──")
    print(f"  Input rows   : {initial_rows:,}")
    print(f"  Removed      : {removed:,} ({removed / initial_rows * 100:.1f}%)")
    print(f"  Output rows  : {len(df):,}")
    print(f"\n✓ Cleaned data saved → {os.path.abspath(CLEANED_DATA_PATH)}")
    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] ── ETL CLEAN COMPLETE ──\n")

    return CLEANED_DATA_PATH


if __name__ == "__main__":
    clean()
