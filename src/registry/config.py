import os
from dataclasses import dataclass
from typing import Optional


NAMING_REGEX = r"^(?P<product>[A-Za-z0-9_-]+)_(?P<doctype>datasheet|package|description)_v(?P<ver>[0-9]+(?:\.[0-9]+)*)\.(?P<ext>pdf|jpg|jpeg|docx?)$"
SUPPORTED_DOC_TYPES = {
    "pdf": "datasheet_pdf",
    "jpg": "package_image",
    "jpeg": "package_image",
    "doc": "description_doc",
    "docx": "description_doc",
}


@dataclass
class RedisQueueConfig:
    host: str = os.getenv("REDIS_HOST", "localhost")
    port: int = int(os.getenv("REDIS_PORT", "6379"))
    db: int = int(os.getenv("REDIS_DB", "0"))
    password: Optional[str] = os.getenv("REDIS_PASSWORD")
    raw_list: str = os.getenv("REDIS_RAW_LIST", "raw-files")
    visibility_timeout: int = int(os.getenv("REDIS_VISIBILITY_SEC", "0"))


@dataclass
class PostgresConfig:
    dsn: str = os.getenv(
        "POSTGRES_DSN",
        "postgresql://asset_user:asset_pass@localhost:5432/asset_registry",
    )
    statement_timeout_ms: int = int(os.getenv("POSTGRES_STATEMENT_TIMEOUT_MS", "30000"))
    minconn: int = int(os.getenv("POSTGRES_MIN_CONN", "1"))
    maxconn: int = int(os.getenv("POSTGRES_MAX_CONN", "10"))


@dataclass
class StorageConfig:
    raw_root: str = os.getenv("RAW_ROOT", "/raw-data")
    batch_size_products: int = int(os.getenv("BATCH_SIZE_PRODUCTS", "5000"))
    hash_chunk_size: int = int(os.getenv("HASH_CHUNK_SIZE", "1048576"))


@dataclass
class AirflowConfig:
    dag_owner: str = os.getenv("AIRFLOW_DAG_OWNER", "asset-team")
    schedule: str = os.getenv("AIRFLOW_SCHEDULE", "@daily")


postgres_config = PostgresConfig()
storage_config = StorageConfig()
airflow_config = AirflowConfig()
redis_queue_config = RedisQueueConfig()
