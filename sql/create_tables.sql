-- ============================================================================
-- Revenue Analytics Data Warehouse — DDL
-- Star Schema: dim_customers, dim_products, dim_date, fact_transactions
-- ============================================================================

-- ── Dimension: Customers ─────────────────────────────────────────────────────
DROP TABLE IF EXISTS fact_transactions CASCADE;
DROP TABLE IF EXISTS dim_customers CASCADE;
DROP TABLE IF EXISTS dim_products CASCADE;
DROP TABLE IF EXISTS dim_date CASCADE;

CREATE TABLE dim_customers (
    customer_id     INTEGER PRIMARY KEY,
    country         VARCHAR(100) NOT NULL,
    first_purchase  TIMESTAMP
);

-- ── Dimension: Products ──────────────────────────────────────────────────────
CREATE TABLE dim_products (
    stock_code      VARCHAR(20) NOT NULL,
    description     VARCHAR(500),
    avg_unit_price  NUMERIC(10, 2),
    PRIMARY KEY (stock_code, description)
);

-- ── Dimension: Date ──────────────────────────────────────────────────────────
CREATE TABLE dim_date (
    date            DATE PRIMARY KEY,
    year            INTEGER NOT NULL,
    month           INTEGER NOT NULL,
    day             INTEGER NOT NULL,
    quarter         INTEGER NOT NULL,
    day_of_week     VARCHAR(15) NOT NULL,
    is_weekend      BOOLEAN NOT NULL DEFAULT FALSE
);

-- ── Fact: Transactions ───────────────────────────────────────────────────────
CREATE TABLE fact_transactions (
    id              SERIAL PRIMARY KEY,
    invoice_no      VARCHAR(20) NOT NULL,
    stock_code      VARCHAR(20) NOT NULL,
    quantity        INTEGER NOT NULL,
    unit_price      NUMERIC(10, 2) NOT NULL,
    total_amount    NUMERIC(12, 2) NOT NULL,
    customer_id     INTEGER,
    country         VARCHAR(100),
    invoice_date    TIMESTAMP NOT NULL
);

-- ── Indexes for common query patterns ────────────────────────────────────────
CREATE INDEX idx_fact_invoice_date ON fact_transactions (invoice_date);
CREATE INDEX idx_fact_customer_id  ON fact_transactions (customer_id);
CREATE INDEX idx_fact_stock_code   ON fact_transactions (stock_code);
CREATE INDEX idx_fact_country      ON fact_transactions (country);
CREATE INDEX idx_fact_invoice_no   ON fact_transactions (invoice_no);
