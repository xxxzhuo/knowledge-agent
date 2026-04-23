import os
from pathlib import Path
from typing import Dict, Tuple

from .config import storage_config
from .name_parser import FilenameParser
from .db import get_conn, insert_batch
from .queue import get_queue


def scan_once(raw_root: str, batch_name: str) -> Tuple[int, int, int]:
    parser = FilenameParser()
    queue = get_queue()
    total = success = failure = 0
    for vendor_dir in sorted(Path(raw_root).glob("*")):
        if not vendor_dir.is_dir():
            continue
        for series_dir in sorted(vendor_dir.glob("*")):
            if not series_dir.is_dir():
                continue
            for product_dir in sorted(series_dir.glob("*")):
                if not product_dir.is_dir():
                    continue
                for version_dir in sorted(product_dir.glob("*")):
                    if not version_dir.is_dir():
                        continue
                    for file_path in version_dir.iterdir():
                        if not file_path.is_file():
                            continue
                        total += 1
                        parsed = parser.parse(file_path.name)
                        if not parsed:
                            failure += 1
                            continue
                        payload = {
                            "vendor": vendor_dir.name,
                            "series": series_dir.name,
                            "product": parsed.product,
                            "version": parsed.version,
                            "document_type": parsed.doc_type,
                            "file_name": file_path.name,
                            "ext": parsed.ext,
                            "storage_path": str(file_path),
                        }
                        try:
                            queue.push(payload)
                            success += 1
                        except Exception:
                            failure += 1
    with get_conn() as conn:
        with conn.cursor() as cur:
            insert_batch(cur, batch_name=batch_name, source_path=raw_root, totals=(total, success, failure))
    return total, success, failure


def main():
    batch_name = os.getenv("BATCH_NAME", "scan-batch")
    totals = scan_once(storage_config.raw_root, batch_name)
    print(f"scan complete: total={totals[0]} success={totals[1]} failure={totals[2]}")


if __name__ == "__main__":
    main()
