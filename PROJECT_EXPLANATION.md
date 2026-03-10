# Revenue Analytics ETL Pipeline — Complete Project Explanation

> **Personal reference document** — explains every decision, process, and technology in this project.

---

## Table of Contents

1. [What Is This Project?](#1-what-is-this-project)
2. [Why This Project Matters](#2-why-this-project-matters)
3. [System Architecture](#3-system-architecture)
4. [The ETL Pipeline — Step by Step](#4-the-etl-pipeline--step-by-step)
5. [Data Warehouse Design](#5-data-warehouse-design)
6. [Pipeline Orchestration (Airflow)](#6-pipeline-orchestration-airflow)
7. [Visualization Dashboard](#7-visualization-dashboard)
8. [Tech Stack — Why Each Tool?](#8-tech-stack--why-each-tool)
9. [Project File Structure Explained](#9-project-file-structure-explained)
10. [Resume Bullet Points](#10-resume-bullet-points)

---

## 1. What Is This Project?

This is an **end-to-end data engineering pipeline** that simulates how a real company would process and analyze their sales data.

Imagine you work at an e-commerce company. Every day, thousands of transactions happen — customers buying products from different countries at different times. The raw transaction data is messy: missing customer IDs, cancelled orders mixed in, inconsistent formats. Your job is to:

1. **Ingest** this raw data from a source (Kaggle dataset)
2. **Clean** it — remove bad records, fix formats, handle missing values
3. **Transform** it — add useful derived columns like total revenue per item, day of week, etc.
4. **Load** it into a structured data warehouse (star schema)
5. **Analyze** it — run SQL queries to find trends, top products, customer segments
6. **Visualize** it — build a dashboard for business stakeholders
7. **Automate** it — schedule the pipeline to run daily with Airflow

This is called an **ETL pipeline** (Extract, Transform, Load) — the backbone of every data-driven company.

---

## 2. Why This Project Matters

In the real world, data engineers build exactly these kinds of systems. Companies like Amazon, Flipkart, and Zomato all have ETL pipelines that process millions of transactions daily. This project demonstrates:

- **Data Engineering fundamentals** — ingestion, cleaning, transformation, loading
- **SQL and database design** — star schema, dimension/fact tables, analytical queries
- **Pipeline orchestration** — automating workflows with Airflow
- **Data visualization** — turning numbers into actionable insights
- **Software engineering practices** — modular code, environment management, Docker

This is not a simple Jupyter notebook analysis. It's a **production-style system** with separate concerns, automation, and deployment infrastructure.

---

## 3. System Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        REVENUE ANALYTICS PIPELINE                       │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│   ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌───────────────┐    │
│   │  KAGGLE   │───▶│  INGEST  │───▶│  CLEAN   │───▶│  DATA         │    │
│   │  DATASET  │    │          │    │  &       │    │  WAREHOUSE    │    │
│   │  (CSV)    │    │ validate │    │ transform│    │  (SQLite/     │    │
│   │           │    │ schema   │    │ enrich   │    │   PostgreSQL) │    │
│   └──────────┘    └──────────┘    └──────────┘    └───────┬───────┘    │
│                                                           │             │
│                    ┌──────────────────────────────────────┤             │
│                    │                                      │             │
│             ┌──────▼──────┐                       ┌──────▼──────┐      │
│             │  STREAMLIT   │                       │   AIRFLOW   │      │
│             │  DASHBOARD   │                       │   (DAG)     │      │
│             │  (4 pages)   │                       │  schedules  │      │
│             │  Plotly       │                       │  all steps  │      │
│             └─────────────┘                       └─────────────┘      │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

The architecture follows a **linear pipeline pattern**: data flows from left to right, getting cleaner and more structured at each stage.

---

## 4. The ETL Pipeline — Step by Step

### Step 0: Download Dataset (`scripts/download_dataset.py`)

**What it does**: Downloads the real [E-Commerce Dataset](https://www.kaggle.com/datasets/carrie1/ecommerce-data) from Kaggle — 541,909 real transactions from a UK-based online retailer (Dec 2010 – Dec 2011).

**Why this dataset?**: It's one of the most popular real-world e-commerce datasets. It has realistic problems (missing values, cancellations, duplicates) that teach you how to handle messy data. The columns are:

| Column | What it is | Example |
|--------|-----------|---------|
| InvoiceNo | Unique invoice ID. Prefix "C" means cancelled | 536365, C536379 |
| StockCode | Product code | 85123A |
| Description | Product name | WHITE HANGING HEART T-LIGHT HOLDER |
| Quantity | How many were bought | 6 |
| InvoiceDate | When the transaction happened | 12/1/2010 8:26 |
| UnitPrice | Price per unit in £ | 2.55 |
| CustomerID | Unique customer ID (can be missing!) | 17850 |
| Country | Customer's country | United Kingdom |

**Why `kagglehub`?**: It's Kaggle's official Python SDK. One function call downloads the dataset. We also built fallback mechanisms (kaggle CLI, manual download instructions) so the script never just crashes.

---

### Step 1: Ingest (`scripts/etl_ingest.py`)

**What it does**:
1. Reads the raw CSV file
2. Validates that all 8 expected columns are present (schema validation)
3. Profiles the data — counts rows, unique values, null percentages
4. Saves a copy to `data/processed/ingested_data.csv`

**Why this step exists separately?**: In real pipelines, ingestion is always separate from cleaning because:
- You want to validate the source data before doing anything to it
- If the schema changes (a new column is added, a column is removed), you catch it HERE, not deep inside your transformation logic
- The raw data is preserved — you can always go back to it

**Why ISO-8859-1 encoding?**: The Kaggle dataset uses special characters (like `£` and accented names) that are encoded in ISO-8859-1 (Western European encoding), NOT UTF-8. If you try to read it with UTF-8, you get `UnicodeDecodeError`. This is a very common real-world issue.

**Key finding**: 24.9% of rows (135,080) have missing CustomerID — this is realistic. Anonymous shoppers who didn't create accounts.

---

### Step 2: Clean & Transform (`scripts/etl_clean.py`)

**What it does**:
1. **Remove cancelled orders** — Rows where InvoiceNo starts with "C" (9,288 rows removed)
2. **Remove invalid data** — Rows with Quantity ≤ 0 or UnitPrice ≤ 0 (3,853 rows)
3. **Parse dates** — Convert string dates to proper datetime objects
4. **Handle missing CustomerIDs** — Fill with -1 sentinel value (not drop! we keep the transaction data)
5. **Remove duplicates** — 5,226 exact duplicate rows
6. **Add derived columns**:
   - `TotalAmount` = Quantity × UnitPrice (the actual revenue per line item)
   - `InvoiceMonth` = e.g., "2011-01" (for monthly grouping)
   - `InvoiceYear` = e.g., 2011
   - `DayOfWeek` = e.g., "Monday" (for day-of-week analysis)
   - `Hour` = 0-23 (for hourly patterns)

**Why sentinel -1 instead of dropping nulls?**:
- Dropping would lose 25% of our data — those transactions still happened and generated revenue
- Using -1 as a sentinel lets us filter these out in customer-specific analyses while keeping them in revenue calculations
- This is a standard industry practice

**Why add derived columns here instead of in SQL?**:
- Pre-computing these in the cleaning step means they're available everywhere — dashboards, notebooks, analytics
- It's more efficient than recalculating inside every query
- The cleaned CSV serves as a "single source of truth" for all downstream consumers

**Result**: 541,909 raw rows → **524,878 clean rows** (only 3.1% removed — the data was relatively clean).

---

### Step 3: Load into Warehouse (`scripts/etl_load.py`)

**What it does**:
1. Connects to the database (SQLite by default, PostgreSQL if configured)
2. Creates the star schema tables (dimensions + facts)
3. Populates dimension tables: customers, products, dates
4. Populates the fact table: all 524,878 transactions

**Why auto-detect SQLite vs PostgreSQL?**: 
- SQLite requires zero setup — it's a single file (`data/warehouse.db`), built into Python
- PostgreSQL is what you'd use in production, but requires installation/Docker
- The script auto-detects: if `POSTGRES_HOST` is set in `.env`, it uses PostgreSQL. Otherwise, SQLite
- This means the project works out of the box for anyone

---

## 5. Data Warehouse Design

We use a **star schema** — the most common design pattern for analytical data warehouses.

```
                    ┌───────────────┐
                    │ dim_customers │
                    ├───────────────┤
                    │ customer_id   │←──┐
                    │ country       │   │
                    │ first_purchase│   │
                    └───────────────┘   │
                                        │
┌──────────────┐    ┌───────────────────┴──────────────────┐    ┌──────────────┐
│ dim_products │    │          fact_transactions            │    │  dim_date    │
├──────────────┤    ├──────────────────────────────────────┤    ├──────────────┤
│ stock_code   │←───│ invoice_no                           │───▶│ date         │
│ description  │    │ stock_code  ─▶ links to dim_products │    │ year         │
│ avg_unit_price│    │ quantity                              │    │ month        │
└──────────────┘    │ unit_price                            │    │ quarter      │
                    │ total_amount                          │    │ day_of_week  │
                    │ customer_id ─▶ links to dim_customers │    │ is_weekend   │
                    │ country                               │    └──────────────┘
                    │ invoice_date ─▶ links to dim_date     │
                    └──────────────────────────────────────┘
```

### Why Star Schema?

- **Optimized for analytics**: Queries are simple — just JOIN the fact table with the dimension you need
- **Industry standard**: Used by Amazon Redshift, Google BigQuery, Snowflake, etc.
- **Denormalized dimensions**: Each dimension is a flat table (not normalized into 3NF). This makes queries faster because you don't need multiple JOINs to get a single attribute
- **Single fact table**: All measurements (quantity, price, revenue) live in one place

### Why separate dimension tables?

- **dim_customers**: Stores each customer once. Without this, the customer's country would be repeated 524K times in the fact table
- **dim_products**: Stores each product once with its average price
- **dim_date**: Pre-computed date attributes. Instead of calling `EXTRACT(DAYOFWEEK FROM date)` in every query, it's already stored. Common in enterprise warehouses

---

## 6. Pipeline Orchestration (Airflow)

**File**: `dags/revenue_etl_dag.py`

### What is Airflow?

Apache Airflow is a workflow orchestration platform. Think of it as a **scheduler on steroids**. Instead of manually running scripts one by one, you define a **DAG** (Directed Acyclic Graph) — a graph of tasks and their dependencies.

### Our DAG

```
download_dataset  →  ingest_raw_data  →  clean_and_transform  →  load_to_warehouse
```

Each arrow means "the next task can only run after the previous one succeeds."

### Why Airflow?

- **Automation**: The pipeline runs automatically on a schedule (daily at 2 AM in our config)
- **Dependency management**: If ingestion fails, cleaning doesn't run — no corrupted data
- **Retry logic**: If a task fails, Airflow retries it (we configured 2 retries with 5-minute delay)
- **Monitoring**: Airflow's web UI shows you which tasks succeeded/failed, how long they took, logs
- **Industry standard**: Used by Airbnb, Spotify, Twitter, Lyft — it's THE orchestration tool for data engineering

### Why `PythonOperator`?

We use `PythonOperator` to call our existing Python functions. This means:
- No code duplication — the same `etl_ingest.py` runs both standalone AND via Airflow
- Easy testing — you can test each script independently before adding it to the DAG

---

## 7. Visualization Dashboard

**File**: `dashboard/app.py`

### 4 Pages

| Page | What it shows | Why it matters |
|------|---------------|----------------|
| **Revenue Overview** | KPI cards (total revenue, orders, items, avg order value), monthly trend chart, day-of-week and hourly patterns | Top-level business health at a glance |
| **Product Analytics** | Top 15 products by revenue, quantity/price distributions, performance table | Identifies bestsellers and dead stock |
| **Geographic Analysis** | Revenue by country (bar + pie chart), country comparison table | Shows which markets are strongest |
| **Customer Insights** | RFM analysis (Recency, Frequency, Monetary), top CLV customers, scatter plot | Segments customers for marketing |

### What is RFM Analysis?

RFM is a customer segmentation technique used by marketers:

- **Recency**: How many days since the customer's last purchase? (lower = better)
- **Frequency**: How many orders did they place? (higher = better)
- **Monetary**: How much total money did they spend? (higher = better)

By combining these three metrics, you can identify:
- **Champions**: Low recency, high frequency, high monetary (your best customers)
- **At Risk**: High recency, used to be frequent (they stopped buying — re-engage them!)
- **New Customers**: Low recency, low frequency (just started — nurture them)

### Why Streamlit + Plotly?

- **Streamlit**: Turns a Python script into a web app with zero frontend code. No HTML/JS needed. Perfect for data dashboards
- **Plotly**: Interactive charts — users can hover, zoom, pan (unlike static matplotlib charts). Looks professional
- Together, you get a beautiful, interactive dashboard in ~300 lines of Python

---

## 8. Tech Stack — Why Each Tool?

| Technology | Role | Why This One? |
|------------|------|---------------|
| **Python** | Core language | #1 language for data engineering. Rich ecosystem (pandas, sqlalchemy, airflow). Every data team uses it |
| **Pandas** | Data manipulation | The standard for tabular data in Python. Read/write CSV, group, aggregate, transform — all in one library. Alternative would be PySpark, but overkill for this scale |
| **SQLAlchemy** | Database ORM | Abstracts away the database dialect — same code works with SQLite AND PostgreSQL. Handles connection pooling, transactions. Industry standard in Python |
| **SQLite** | Local warehouse | Zero setup — built into Python as `sqlite3`. Perfect for development/testing. A single file (`warehouse.db`). In production, you'd swap to PostgreSQL |
| **PostgreSQL** | Production warehouse | The most popular open-source relational database. Supports advanced analytics (window functions, CTEs). Used by Instagram, Spotify, Apple |
| **Apache Airflow** | Orchestration | Industry-standard workflow scheduler. Manages task dependencies, retries, scheduling. Created by Airbnb, now Apache top-level project |
| **Streamlit** | Dashboard framework | Fastest way to build data dashboards in Python. No frontend skills needed. Hot-reload during development |
| **Plotly** | Interactive charts | Beautiful, interactive charts. Hover tooltips, zoom, export. Works natively with Pandas DataFrames |
| **Docker** | Containerization | Packages the entire stack (Postgres + Airflow + Dashboard) into containers. "Works on my machine" → "Works on ANY machine" |
| **Kaggle / kagglehub** | Dataset source | Official Kaggle SDK. One function call downloads the dataset. Handles authentication automatically |
| **python-dotenv** | Configuration | Loads `.env` files into environment variables. Keeps secrets (passwords) out of code. Standard practice |

### Tools We Chose NOT to Use (and why)

| Tool | Why not? |
|------|----------|
| **PySpark** | Overkill for 500K rows. Spark shines at millions/billions of rows |
| **dbt** | Great for SQL transformations in production, but adds complexity for a learning project |
| **Snowflake/BigQuery** | Cloud warehouses need accounts and cost money. SQLite/PostgreSQL demonstrates the same concepts locally |
| **Matplotlib** | Static charts. Plotly gives interactivity for free |

---

## 9. Project File Structure Explained

```
revenue-analytics-pipeline/
│
├── data/
│   ├── raw/                        # Untouched data from Kaggle
│   │   └── ecommerce_data.csv      #   541,909 rows, 43.5 MB
│   ├── processed/
│   │   ├── ingested_data.csv       #   After schema validation (Step 1)
│   │   └── cleaned_data.csv        #   After cleaning (Step 2), 524,878 rows
│   └── warehouse.db                # SQLite database (Step 3)
│
├── notebooks/                      # Interactive Jupyter notebooks
│   ├── 01_data_ingestion.ipynb     #   Load → validate → profile
│   ├── 02_data_cleaning.ipynb      #   Clean → transform → enrich
│   ├── 03_eda.ipynb                #   Plotly charts, trends, RFM
│   ├── 04_data_loading.ipynb       #   Create star schema → load
│   └── 05_analytics_queries.ipynb  #   SQL analytics against warehouse
│
├── scripts/                        # Standalone Python scripts (for Airflow)
│   ├── download_dataset.py         #   Kaggle dataset downloader
│   ├── etl_ingest.py               #   Step 1: Ingest
│   ├── etl_clean.py                #   Step 2: Clean + Transform
│   ├── etl_load.py                 #   Step 3: Load to warehouse
│   └── generate_dataset.py         #   (Optional) synthetic data fallback
│
├── sql/
│   ├── create_tables.sql           #   DDL: star schema definition
│   └── analytics_queries.sql       #   10 analytical SQL queries
│
├── dags/
│   └── revenue_etl_dag.py          #   Airflow DAG definition
│
├── dashboard/
│   └── app.py                      #   Streamlit + Plotly dashboard
│
├── docker/
│   ├── Dockerfile.airflow          #   Airflow container config
│   └── Dockerfile.dashboard        #   Dashboard container config
│
├── docker-compose.yml              #   Full-stack deployment
├── requirements.txt                #   Python dependencies
├── .env.example                    #   Environment variable template
├── .gitignore                      #   Git ignore rules
└── README.md                       #   Project documentation
```

### Why both notebooks AND scripts?

| Notebooks (`.ipynb`) | Scripts (`.py`) |
|-----------------------|-----------------|
| For **exploration** — run cell by cell, see outputs inline | For **automation** — run end-to-end with no interaction |
| Good for EDA, debugging, presentations | Good for Airflow, cron jobs, CI/CD |
| Show your thought process | Show production-readiness |
| Used by data scientists | Used by data engineers |

Having both shows you understand the full spectrum — from exploration to production.

---

## 10. Resume Bullet Points

Use these 4 points on your resume under a "Projects" section:

---

### Revenue Analytics ETL Pipeline

> **Built an end-to-end data engineering pipeline** processing 541K+ real e-commerce transactions from Kaggle, implementing a 3-stage ETL workflow (Ingest → Clean → Load) using Python and Pandas that reduced raw data quality issues by 3.1% through automated handling of cancelled orders, null values, and duplicates.

> **Designed and implemented a star-schema data warehouse** with dimension tables (customers, products, dates) and a fact table (524K+ transactions), using SQLAlchemy ORM for database-agnostic loading across SQLite and PostgreSQL backends.

> **Developed an interactive 4-page analytics dashboard** using Streamlit and Plotly, featuring revenue trend analysis, product performance rankings, geographic revenue breakdowns, and RFM-based customer segmentation across 38 countries and 4,300+ customers.

> **Engineered a fully automated pipeline** using Apache Airflow DAGs with task dependency management and retry logic, supported by Docker Compose for containerized deployment of the complete stack (database, orchestrator, and dashboard).

---

### Shorter version (if space is tight):

> Built an end-to-end ETL pipeline processing 541K+ e-commerce transactions using Python, Pandas, SQLAlchemy, and a star-schema warehouse (SQLite/PostgreSQL). Developed an interactive Streamlit + Plotly dashboard with revenue analytics, RFM customer segmentation, and geographic analysis. Automated pipeline orchestration with Apache Airflow DAGs and containerized deployment via Docker.

---

*This document is for personal reference. Last updated: March 2026.*
