"""
revenue_etl_dag.py
------------------
Apache Airflow DAG for the Revenue Analytics ETL Pipeline.

Schedule: Daily at 02:00 UTC
Tasks:    generate_data → ingest → clean → load

Each task calls the corresponding Python script.
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator

import sys
import os

# Add project root to path so scripts can be imported
PROJECT_ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, PROJECT_ROOT)

# ── Default args ──────────────────────────────────────────────────────────────
default_args = {
    "owner": "data-engineering",
    "depends_on_past": False,
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "start_date": datetime(2024, 1, 1),
}

# ── DAG Definition ────────────────────────────────────────────────────────────
with DAG(
    dag_id="revenue_analytics_etl",
    default_args=default_args,
    description="End-to-end ETL pipeline for e-commerce revenue analytics",
    schedule_interval="0 2 * * *",  # Daily at 2 AM UTC
    catchup=False,
    tags=["etl", "revenue", "analytics"],
) as dag:

    # Task 1: Download dataset from Kaggle
    download_data = BashOperator(
        task_id="download_dataset",
        bash_command=f"python {os.path.join(PROJECT_ROOT, 'scripts', 'download_dataset.py')}",
    )

    # Task 2: Ingest raw data
    def run_ingest():
        from scripts.etl_ingest import ingest
        ingest()

    ingest_task = PythonOperator(
        task_id="ingest_raw_data",
        python_callable=run_ingest,
    )

    # Task 3: Clean and transform
    def run_clean():
        from scripts.etl_clean import clean
        clean()

    clean_task = PythonOperator(
        task_id="clean_and_transform",
        python_callable=run_clean,
    )

    # Task 4: Load into warehouse
    def run_load():
        from scripts.etl_load import load
        load()

    load_task = PythonOperator(
        task_id="load_to_warehouse",
        python_callable=run_load,
    )

    # ── Task Dependencies ─────────────────────────────────────────────────
    download_data >> ingest_task >> clean_task >> load_task
