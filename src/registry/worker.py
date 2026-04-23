import os
from datetime import datetime
from typing import Any, Dict, Optional

from .config import storage_config
from .db import deactivate_previous, ensure_product, get_conn, log_audit, upsert_document
from .metadata_extractors import extract_doc_metadata, extract_image_metadata, extract_pdf_metadata
from .name_parser import FilenameParser
from .queue import get_queue
from .utils import compute_hashes, ensure_exists, file_times, sniff_mime


def _fetch_same_version(cur, product_id: str, document_type: str, version: str, sha256: str) -> Dict[str, Any]:
    cur.execute(
        """
        select document_id, file_hash_sha256, is_active
        from document_registry
        where product_id = %s and document_type = %s and version = %s and file_hash_sha256 = %s
        """,
        (product_id, document_type, version, sha256),
    )
    row = cur.fetchone()
    return {"document_id": str(row[0]), "is_active": row[2]} if row else {}


def _fetch_any_same_version(cur, product_id: str, document_type: str, version: str) -> Optional[Dict[str, Any]]:
    cur.execute(
        """
        select document_id, file_hash_sha256 from document_registry
        where product_id = %s and document_type = %s and version = %s and is_active = true
        order by ingest_time desc limit 1
        """,
        (product_id, document_type, version),
    )
    row = cur.fetchone()
    if not row:
        return None
    return {"document_id": str(row[0]), "file_hash_sha256": row[1]}


def _exists_same_hash_other_version(cur, product_id: str, document_type: str, version: str, sha256: str) -> bool:
    cur.execute(
        """
        select 1 from document_registry
        where product_id = %s and document_type = %s and version <> %s and file_hash_sha256 = %s
        limit 1
        """,
        (product_id, document_type, version, sha256),
    )
    return cur.fetchone() is not None


def build_document_record(msg: Dict[str, Any], storage_path: str, hashes: Dict[str, Any], meta: Dict[str, Any], mime: Optional[str]) -> Dict[str, Any]:
    created_ts, modified_ts = file_times(storage_path)
    return {
        "product_id": msg["product_id"],
        "document_type": msg["document_type"],
        "version": msg["version"],
        "file_name": msg["file_name"],
        "file_extension": msg["ext"],
        "storage_path": storage_path,
        "file_size_bytes": hashes["size"],
        "file_hash_sha256": hashes["sha256"],
        "file_hash_md5": hashes["md5"],
        "page_count": meta.get("page_count") or meta.get("doc_page_count") or meta.get("img_width"),
        "mime_type": mime,
        "language": None,
        "ingest_batch_id": msg.get("ingest_batch_id"),
        "is_active": True,
        "producer": meta.get("producer"),
        "creator": meta.get("creator"),
        "pdf_version": meta.get("pdf_version"),
        "pdf_creation_time": _safe_time(meta.get("pdf_creation_time")),
        "pdf_mod_time": _safe_time(meta.get("pdf_mod_time")),
        "img_width": meta.get("img_width"),
        "img_height": meta.get("img_height"),
        "img_color_mode": meta.get("img_color_mode"),
        "img_dpi": meta.get("img_dpi"),
        "doc_author": meta.get("doc_author"),
        "doc_word_count": meta.get("doc_word_count"),
        "doc_page_count": meta.get("doc_page_count"),
    }


def _safe_time(val: Any) -> Optional[datetime]:
    if not val:
        return None
    try:
        if isinstance(val, datetime):
            return val
        return datetime.fromisoformat(str(val).replace("D:", ""))
    except Exception:
        return None


def handle_message(msg: Dict[str, Any]) -> None:
    storage_path = msg["storage_path"]
    ensure_exists(storage_path)
    hashes_sha256, hashes_md5, size_bytes = compute_hashes(storage_path, storage_config.hash_chunk_size)
    mime = sniff_mime(storage_path)
    ext = msg["ext"].lower()
    meta: Dict[str, Any] = {}
    if ext in {"pdf"}:
        meta.update(extract_pdf_metadata(storage_path))
    elif ext in {"jpg", "jpeg", "png"}:
        meta.update(extract_image_metadata(storage_path))
    elif ext in {"doc", "docx"}:
        meta.update(extract_doc_metadata(storage_path))
    hashes = {"sha256": hashes_sha256, "md5": hashes_md5, "size": size_bytes}
    with get_conn() as conn:
        with conn.cursor() as cur:
            product_id = ensure_product(cur, msg["vendor"], msg["series"], msg["product"])
            msg["product_id"] = product_id
            existing_same_hash = _fetch_same_version(cur, product_id, msg["document_type"], msg["version"], hashes_sha256)
            if existing_same_hash:
                log_audit(cur, existing_same_hash["document_id"], "updated", "worker", "duplicate file observed")
                return
            existing_active = _fetch_any_same_version(cur, product_id, msg["document_type"], msg["version"])
            doc_record = build_document_record(msg, storage_path, hashes, meta, mime)
            if existing_active:
                deactivate_previous(cur, product_id, msg["document_type"], msg["version"])
                document_id = upsert_document(cur, doc_record)
                log_audit(cur, document_id, "replaced", "worker", "same version hash changed")
            else:
                document_id = upsert_document(cur, doc_record)
                log_audit(cur, document_id, "created", "worker", "new document")
            if _exists_same_hash_other_version(cur, product_id, msg["document_type"], msg["version"], hashes_sha256):
                log_audit(cur, document_id, "updated", "worker", "hash matches another version")


def main():
    parser = FilenameParser()
    queue = get_queue()
    while True:
        payload = queue.pop(block=True, timeout=5)
        if not payload:
            continue
        if not parser.parse(payload.get("file_name", "")):
            continue
        try:
            handle_message(payload)
        except Exception as exc:
            print(f"error processing {payload.get('storage_path')}: {exc}")


if __name__ == "__main__":
    main()
