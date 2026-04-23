import hashlib
import os
from typing import Dict, Optional, Tuple

import filetype
import magic


def compute_hashes(path: str, chunk_size: int) -> Tuple[str, str, int]:
    sha256 = hashlib.sha256()
    md5 = hashlib.md5()
    size = 0
    with open(path, "rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            size += len(chunk)
            sha256.update(chunk)
            md5.update(chunk)
    return sha256.hexdigest(), md5.hexdigest(), size


def file_times(path: str) -> Tuple[float, float]:
    stat = os.stat(path)
    return stat.st_ctime, stat.st_mtime


def sniff_mime(path: str) -> Optional[str]:
    guessed = filetype.guess(path)
    if guessed:
        return guessed.mime
    try:
        return magic.from_file(path, mime=True)
    except Exception:
        return None


def ensure_exists(path: str) -> None:
    if not os.path.exists(path):
        raise FileNotFoundError(f"Missing file: {path}")
