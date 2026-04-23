import os
import sys
from datetime import datetime

from airflow import DAG
from airflow.operators.python import PythonOperator

# Allow Airflow to import project modules
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)

from src.registry import scanner  # noqa: E402
from src.registry.config import airflow_config, storage_config  # noqa: E402


def run_scan(**context):
    batch_name = context.get("dag_run").run_id if context.get("dag_run") else f"scan-{datetime.utcnow().isoformat()}"
    totals = scanner.scan_once(storage_config.raw_root, batch_name)
    print(f"scan finished: total={totals[0]} success={totals[1]} failure={totals[2]}")


default_args = {
    "owner": airflow_config.dag_owner,
    "depends_on_past": False,
    "start_date": datetime(2024, 1, 1),
    "retries": 0,
}

with DAG(
    dag_id="scan_and_enqueue",
    default_args=default_args,
    schedule=airflow_config.schedule,
    catchup=False,
    max_active_runs=1,
    tags=["asset-registry"],
) as dag:
    scan_task = PythonOperator(
        task_id="scan_raw_storage",
        python_callable=run_scan,
        provide_context=True,
    )

    scan_task
