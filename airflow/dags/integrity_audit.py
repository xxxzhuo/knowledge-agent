import os
import sys
from datetime import datetime
from typing import List, Tuple

from airflow import DAG
from airflow.operators.python import PythonOperator

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)

from src.registry.config import airflow_config, storage_config  # noqa: E402
from src.registry.db import get_conn, log_audit  # noqa: E402
from src.registry.utils import compute_hashes, ensure_exists  # noqa: E402


def _select_active(limit: int) -> List[Tuple[str, str, str, str]]:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                select document_id, storage_path, file_hash_sha256, document_type
                from document_registry
                where is_active = true
                order by ingest_time desc
                limit %s
                """,
                (limit,),
            )
            return cur.fetchall()


def audit_sample(sample_size: int = 100):
    rows = _select_active(sample_size)
    for document_id, path, stored_hash, document_type in rows:
        try:
            ensure_exists(path)
            sha256, _, _ = compute_hashes(path, storage_config.hash_chunk_size)
            if sha256 != stored_hash:
                with get_conn() as conn:
                    with conn.cursor() as cur:
                        log_audit(cur, document_id, "checksum_failed", "auditor", f"type={document_type} path={path}")
            else:
                with get_conn() as conn:
                    with conn.cursor() as cur:
                        log_audit(cur, document_id, "updated", "auditor", "checksum_ok")
        except FileNotFoundError:
            with get_conn() as conn:
                with conn.cursor() as cur:
                    log_audit(cur, document_id, "deleted", "auditor", f"missing file {path}")
        except Exception as exc:
            with get_conn() as conn:
                with conn.cursor() as cur:
                    log_audit(cur, document_id, "updated", "auditor", f"audit error: {exc}")


default_args = {
    "owner": airflow_config.dag_owner,
    "depends_on_past": False,
    "start_date": datetime(2024, 1, 1),
    "retries": 0,
}

with DAG(
    dag_id="integrity_audit",
    default_args=default_args,
    schedule="@weekly",
    catchup=False,
    max_active_runs=1,
    tags=["asset-registry", "audit"],
) as dag:
    audit_task = PythonOperator(
        task_id="audit_active_documents",
        python_callable=audit_sample,
        op_kwargs={"sample_size": int(os.getenv("AUDIT_SAMPLE_SIZE", "100"))},
    )

    audit_task
