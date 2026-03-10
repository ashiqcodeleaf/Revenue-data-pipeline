# 📊 Revenue Analytics ETL Pipeline

End-to-end data engineering pipeline for e-commerce revenue analytics. Ingests real Kaggle transaction data, cleans/transforms it, loads into a PostgreSQL data warehouse, and surfaces insights via a Streamlit dashboard — orchestrated with Apache Airflow and containerized with Docker.

## Architecture

```
 ┌─────────────┐     ┌─────────────┐     ┌─────────────┐     ┌──────────────┐
 │   Kaggle     │────▶│   Ingest    │────▶│   Clean &   │────▶│  PostgreSQL  │
 │  Dataset     │     │  (validate) │     │  Transform  │     │  Warehouse   │
 └─────────────┘     └─────────────┘     └─────────────┘     └──────┬───────┘
                                                                     │
                     ┌─────────────────────────────────────────────────┤
                     │                                                 │
              ┌──────▼──────┐                                  ┌──────▼──────┐
              │  Streamlit   │                                  │   Airflow   │
              │  Dashboard   │                                  │   (DAG)     │
              └─────────────┘                                  └─────────────┘
```

## Tech Stack

| Component       | Technology                |
|-----------------|---------------------------|
| Language        | Python 3.11              |
| Data Processing | Pandas, NumPy            |
| Database        | PostgreSQL 15            |
| ORM             | SQLAlchemy               |
| Orchestration   | Apache Airflow 2.8       |
| Dashboard       | Streamlit + Plotly       |
| Containers      | Docker + Docker Compose  |

## Project Structure

```
revenue-analytics-pipeline/
├── data/raw/                       # Raw CSV from Kaggle
├── data/processed/                 # Cleaned & transformed data
├── notebooks/
│   ├── 01_data_ingestion.ipynb     # Load & inspect raw data
│   ├── 02_data_cleaning.ipynb      # Clean & transform
│   ├── 03_eda.ipynb                # Exploratory data analysis
│   ├── 04_data_loading.ipynb       # Load into PostgreSQL
│   └── 05_analytics_queries.ipynb  # SQL analytics
├── scripts/
│   ├── download_dataset.py         # Download from Kaggle
│   ├── etl_ingest.py               # ETL Step 1
│   ├── etl_clean.py                # ETL Step 2
│   └── etl_load.py                 # ETL Step 3
├── sql/
│   ├── create_tables.sql           # Star schema DDL
│   └── analytics_queries.sql       # 10 analytical queries
├── dags/
│   └── revenue_etl_dag.py          # Airflow DAG
├── dashboard/
│   └── app.py                      # Streamlit dashboard
├── docker/
│   ├── Dockerfile.airflow
│   └── Dockerfile.dashboard
├── docker-compose.yml
├── requirements.txt
└── .env.example
```

## Quick Start

### 1. Set up Kaggle credentials

```bash
# Create Kaggle API token: https://www.kaggle.com/settings → API → Create New Token
# Save kaggle.json to:
#   Windows: C:\Users\<YOU>\.kaggle\kaggle.json
#   Linux:   ~/.kaggle/kaggle.json
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Download dataset

```bash
python scripts/download_dataset.py
```

### 4. Run ETL pipeline (standalone)

```bash
python scripts/etl_ingest.py
python scripts/etl_clean.py
# python scripts/etl_load.py   # requires PostgreSQL
```

### 5. Run dashboard

```bash
streamlit run dashboard/app.py
```

### 6. Docker deployment (full stack)

```bash
docker-compose up -d
```

| Service          | URL                       |
|------------------|---------------------------|
| Dashboard        | http://localhost:8501      |
| Airflow UI       | http://localhost:8080      |
| PostgreSQL       | localhost:5432             |

**Airflow login**: admin / admin

## Dataset

[E-Commerce Data (Kaggle)](https://www.kaggle.com/datasets/carrie1/ecommerce-data) — 541,909 transactions from a UK-based online retail store (Dec 2010 – Dec 2011).

| Column      | Description                        |
|-------------|------------------------------------|
| InvoiceNo   | Invoice number (C prefix = cancel) |
| StockCode   | Product code                       |
| Description | Product name                       |
| Quantity    | Quantity per transaction item      |
| InvoiceDate | Date and time of invoice           |
| UnitPrice   | Price per unit (£)                 |
| CustomerID  | Unique customer identifier         |
| Country     | Country of customer                |

## Dashboard Pages

- **Revenue Overview** — KPI cards, monthly trends, day-of-week and hourly patterns
- **Product Analytics** — Top products, quantity/price distributions, performance table
- **Geographic Analysis** — Revenue by country, share breakdown, country table
- **Customer Insights** — RFM analysis, top CLV customers, frequency vs. monetary scatter

## License

MIT
