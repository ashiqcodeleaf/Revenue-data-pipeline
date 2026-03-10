"""
etl_load.py
-----------
Step 3 of the ETL pipeline: Load cleaned data into the data warehouse.

Supports two backends:
  - SQLite   (default, zero setup — stored at data/warehouse.db)
  - PostgreSQL (when POSTGRES_HOST is set in .env)

Creates a star-schema with:
  - dim_customers
  - dim_products
  - dim_date
  - fact_transactions

Usage:
    python scripts/etl_load.py
"""

import os
import sys
import pandas as pd
from datetime import datetime
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE_DIR = os.path.join(os.path.dirname(__file__), "..")
CLEANED_DATA_PATH = os.path.join(BASE_DIR, "data", "processed", "cleaned_data.csv")
SQL_DIR = os.path.join(BASE_DIR, "sql")
SQLITE_PATH = os.path.join(BASE_DIR, "data", "warehouse.db")

# Load env
load_dotenv(os.path.join(BASE_DIR, ".env"))


def get_engine():
    """Create SQLAlchemy engine — uses SQLite by default, PostgreSQL if configured."""
    pg_host = os.getenv("POSTGRES_HOST")

    if pg_host:
        # PostgreSQL mode
        user = os.getenv("POSTGRES_USER", "revenue_user")
        password = os.getenv("POSTGRES_PASSWORD", "revenue_pass_2024")
        port = os.getenv("POSTGRES_PORT", "5432")
        db = os.getenv("POSTGRES_DB", "revenue_warehouse")
        url = f"postgresql+psycopg2://{user}:{password}@{pg_host}:{port}/{db}"
        print(f"  Backend: PostgreSQL ({pg_host}:{port}/{db})")
    else:
        # SQLite mode (default — zero setup)
        os.makedirs(os.path.dirname(SQLITE_PATH), exist_ok=True)
        url = f"sqlite:///{SQLITE_PATH}"
        print(f"  Backend: SQLite ({os.path.abspath(SQLITE_PATH)})")

    return create_engine(url, echo=False)


def create_tables_sqlite(engine):
    """Create warehouse tables using SQLite-compatible DDL."""
    ddl = """
    DROP TABLE IF EXISTS fact_transactions;
    DROP TABLE IF EXISTS dim_customers;
    DROP TABLE IF EXISTS dim_products;
    DROP TABLE IF EXISTS dim_date;

    CREATE TABLE dim_customers (
        customer_id     INTEGER PRIMARY KEY,
        country         TEXT NOT NULL,
        first_purchase  TEXT
    );

    CREATE TABLE dim_products (
        stock_code      TEXT NOT NULL,
        description     TEXT,
        avg_unit_price  REAL,
        PRIMARY KEY (stock_code, description)
    );

    CREATE TABLE dim_date (
        date            TEXT PRIMARY KEY,
        year            INTEGER NOT NULL,
        month           INTEGER NOT NULL,
        day             INTEGER NOT NULL,
        quarter         INTEGER NOT NULL,
        day_of_week     TEXT NOT NULL,
        is_weekend      INTEGER NOT NULL DEFAULT 0
    );

    CREATE TABLE fact_transactions (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        invoice_no      TEXT NOT NULL,
        stock_code      TEXT NOT NULL,
        quantity         INTEGER NOT NULL,
        unit_price      REAL NOT NULL,
        total_amount    REAL NOT NULL,
        customer_id     INTEGER,
        country         TEXT,
        invoice_date    TEXT NOT NULL
    );
    """
    with engine.begin() as conn:
        for stmt in ddl.split(";"):
            stmt = stmt.strip()
            if stmt:
                conn.execute(text(stmt))


def create_tables_postgres(engine):
    """Execute PostgreSQL DDL script."""
    ddl_path = os.path.join(SQL_DIR, "create_tables.sql")
    if not os.path.exists(ddl_path):
        print(f"✗ DDL file not found: {ddl_path}")
        sys.exit(1)

    with open(ddl_path, "r") as f:
        ddl_sql = f.read()

    with engine.begin() as conn:
        for stmt in ddl_sql.split(";"):
            stmt = stmt.strip()
            if stmt:
                conn.execute(text(stmt))


def load_dimensions(engine, df):
    """Populate dimension tables from cleaned data."""

    # ── dim_customers ─────────────────────────────────────────────────────
    customers = (
        df[df["CustomerID"] != -1][["CustomerID", "Country"]]
        .drop_duplicates(subset=["CustomerID"])
        .rename(columns={"CustomerID": "customer_id", "Country": "country"})
    )
    customers["first_purchase"] = (
        df[df["CustomerID"] != -1]
        .groupby("CustomerID")["InvoiceDate"]
        .min()
        .reindex(customers["customer_id"])
        .values
    )
    customers["first_purchase"] = customers["first_purchase"].astype(str)
    customers.to_sql("dim_customers", engine, if_exists="replace", index=False)
    print(f"  ✓ dim_customers: {len(customers):,} rows")

    # ── dim_products ──────────────────────────────────────────────────────
    products = (
        df[["StockCode", "Description", "UnitPrice"]]
        .groupby(["StockCode", "Description"])
        .agg(avg_unit_price=("UnitPrice", "mean"))
        .reset_index()
        .rename(columns={"StockCode": "stock_code", "Description": "description"})
    )
    products["avg_unit_price"] = products["avg_unit_price"].round(2)
    products.to_sql("dim_products", engine, if_exists="replace", index=False)
    print(f"  ✓ dim_products : {len(products):,} rows")

    # ── dim_date ──────────────────────────────────────────────────────────
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
    dates = df["InvoiceDate"].dt.date.unique()
    date_df = pd.DataFrame({"date": pd.to_datetime(dates)})
    date_df["year"] = date_df["date"].dt.year
    date_df["month"] = date_df["date"].dt.month
    date_df["day"] = date_df["date"].dt.day
    date_df["quarter"] = date_df["date"].dt.quarter
    date_df["day_of_week"] = date_df["date"].dt.day_name()
    date_df["is_weekend"] = (date_df["date"].dt.dayofweek >= 5).astype(int)
    date_df["date"] = date_df["date"].dt.strftime("%Y-%m-%d")
    date_df = date_df.sort_values("date").reset_index(drop=True)
    date_df.to_sql("dim_date", engine, if_exists="replace", index=False)
    print(f"  ✓ dim_date     : {len(date_df):,} rows")


def load_facts(engine, df):
    """Populate fact_transactions from cleaned data."""
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
    facts = df.rename(columns={
        "InvoiceNo": "invoice_no",
        "StockCode": "stock_code",
        "Quantity": "quantity",
        "UnitPrice": "unit_price",
        "TotalAmount": "total_amount",
        "CustomerID": "customer_id",
        "Country": "country",
        "InvoiceDate": "invoice_date",
    })[
        ["invoice_no", "stock_code", "quantity", "unit_price",
         "total_amount", "customer_id", "country", "invoice_date"]
    ].copy()

    facts["invoice_date"] = facts["invoice_date"].astype(str)
    facts.to_sql("fact_transactions", engine, if_exists="replace", index=False,
                 chunksize=5000)
    print(f"  ✓ fact_transactions: {len(facts):,} rows")


def load():
    """Main load function."""
    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] ── ETL LOAD STARTED ──")

    if not os.path.exists(CLEANED_DATA_PATH):
        print(f"✗ Cleaned data not found: {CLEANED_DATA_PATH}")
        print("  Run `python scripts/etl_clean.py` first.")
        sys.exit(1)

    df = pd.read_csv(CLEANED_DATA_PATH, encoding="utf-8")
    print(f"✓ Loaded {len(df):,} cleaned rows")

    engine = get_engine()

    # Create tables (auto-detect backend)
    is_postgres = "postgresql" in str(engine.url)
    if is_postgres:
        create_tables_postgres(engine)
    else:
        create_tables_sqlite(engine)
    print("✓ Warehouse tables created")

    # Load dimension tables
    print("\n── Loading Dimensions ──")
    load_dimensions(engine, df)

    # Load fact table
    print("\n── Loading Facts ──")
    load_facts(engine, df)

    # Verify
    print("\n── Verification ──")
    tables = ["dim_customers", "dim_products", "dim_date", "fact_transactions"]
    with engine.connect() as conn:
        for table in tables:
            count = conn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()
            print(f"  {table:<25s}: {count:>8,} rows")

    print(f"\n[{datetime.now():%Y-%m-%d %H:%M:%S}] ── ETL LOAD COMPLETE ──\n")


if __name__ == "__main__":
    load()
