import contextlib
from typing import Any, Dict, Optional, Tuple

import psycopg2
from psycopg2.extras import DictCursor
from psycopg2.pool import SimpleConnectionPool

from .config import postgres_config

_pool: Optional[SimpleConnectionPool] = None


def _pool_instance() -> SimpleConnectionPool:
    global _pool
    if _pool is None:
        _pool = SimpleConnectionPool(
            minconn=postgres_config.minconn,
            maxconn=postgres_config.maxconn,
            dsn=postgres_config.dsn,
        )
    return _pool


@contextlib.contextmanager
def get_conn():
    pool = _pool_instance()
    conn = pool.getconn()
    try:
        conn.autocommit = False
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        pool.putconn(conn)


def ensure_product(cur: DictCursor, vendor: str, series: str, product: str, category: Optional[str] = None) -> str:
    cur.execute(
        """
        insert into product_registry (vendor_name, series_name, product_name, category)
        values (%s, %s, %s, %s)
        on conflict (vendor_name, product_name) do update set series_name = excluded.series_name
        returning product_id
        """,
        (vendor, series, product, category),
    )
    row = cur.fetchone()
    return str(row[0])


def insert_batch(cur: DictCursor, batch_name: str, source_path: str, totals: Tuple[int, int, int]) -> str:
    cur.execute(
        """
        insert into ingest_batch_registry (batch_name, source_path, total_files, success_count, failure_count, start_time, end_time)
        values (%s, %s, %s, %s, %s, now(), now())
        returning batch_id
        """,
        (batch_name, source_path, totals[0], totals[1], totals[2]),
    )
    return str(cur.fetchone()[0])


def upsert_document(cur: DictCursor, doc: Dict[str, Any]) -> str:
    cur.execute(
        """
        insert into document_registry (
            product_id, document_type, version, file_name, file_extension, storage_path,
            file_size_bytes, file_hash_sha256, file_hash_md5, page_count, mime_type,
            language, ingest_batch_id, ingest_time, is_active, producer, creator,
            pdf_version, pdf_creation_time, pdf_mod_time, img_width, img_height,
            img_color_mode, img_dpi, doc_author, doc_word_count, doc_page_count
        ) values (
            %(product_id)s, %(document_type)s, %(version)s, %(file_name)s, %(file_extension)s,
            %(storage_path)s, %(file_size_bytes)s, %(file_hash_sha256)s, %(file_hash_md5)s,
            %(page_count)s, %(mime_type)s, %(language)s, %(ingest_batch_id)s, now(),
            %(is_active)s, %(producer)s, %(creator)s, %(pdf_version)s, %(pdf_creation_time)s,
            %(pdf_mod_time)s, %(img_width)s, %(img_height)s, %(img_color_mode)s,
            %(img_dpi)s, %(doc_author)s, %(doc_word_count)s, %(doc_page_count)s
        )
        on conflict on constraint document_registry_natural_key do update set
            file_size_bytes = excluded.file_size_bytes,
            file_hash_sha256 = excluded.file_hash_sha256,
            file_hash_md5 = excluded.file_hash_md5,
            page_count = excluded.page_count,
            mime_type = excluded.mime_type,
            ingest_batch_id = excluded.ingest_batch_id,
            ingest_time = now(),
            is_active = excluded.is_active
        returning document_id
        """,
        doc,
    )
    return str(cur.fetchone()[0])


def deactivate_previous(cur: DictCursor, product_id: str, document_type: str, version: str) -> None:
    cur.execute(
        """update document_registry set is_active = false where product_id = %s and document_type = %s and version = %s""",
        (product_id, document_type, version),
    )


def log_audit(cur: DictCursor, document_id: str, event_type: str, operator: str, message: str) -> None:
    cur.execute(
        """insert into file_audit_log (document_id, event_type, operator, message) values (%s, %s, %s, %s)""",
        (document_id, event_type, operator, message),
    )
