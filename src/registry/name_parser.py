import re
from dataclasses import dataclass
from typing import Optional

from .config import NAMING_REGEX, SUPPORTED_DOC_TYPES


@dataclass
class ParsedName:
    product: str
    doc_type: str
    version: str
    ext: str


class FilenameParser:
    def __init__(self, pattern: str = NAMING_REGEX):
        self._pattern = re.compile(pattern)

    def parse(self, filename: str) -> Optional[ParsedName]:
        match = self._pattern.match(filename)
        if not match:
            return None
        ext = match.group("ext").lower()
        doc_type = SUPPORTED_DOC_TYPES.get(ext)
        if not doc_type:
            return None
        return ParsedName(
            product=match.group("product"),
            doc_type=doc_type,
            version=match.group("ver"),
            ext=ext,
        )
