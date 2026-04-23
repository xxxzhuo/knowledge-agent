from typing import Dict, Optional

from PIL import Image
from docx import Document
from pypdf import PdfReader


def extract_pdf_metadata(path: str) -> Dict[str, Optional[str]]:
    info: Dict[str, Optional[str]] = {
        "producer": None,
        "creator": None,
        "pdf_version": None,
        "pdf_creation_time": None,
        "pdf_mod_time": None,
        "page_count": None,
    }
    try:
        reader = PdfReader(path, strict=False)
        info["page_count"] = len(reader.pages)
        meta = reader.metadata or {}
        info["producer"] = str(meta.get("/Producer")) if meta.get("/Producer") else None
        info["creator"] = str(meta.get("/Creator")) if meta.get("/Creator") else None
        info["pdf_version"] = getattr(reader, "pdf_header", None)
        info["pdf_creation_time"] = str(meta.get("/CreationDate")) if meta.get("/CreationDate") else None
        info["pdf_mod_time"] = str(meta.get("/ModDate")) if meta.get("/ModDate") else None
    except Exception:
        return info
    return info


def extract_image_metadata(path: str) -> Dict[str, Optional[str]]:
    info: Dict[str, Optional[str]] = {
        "img_width": None,
        "img_height": None,
        "img_color_mode": None,
        "img_dpi": None,
    }
    try:
        with Image.open(path) as img:
            width, height = img.size
            info["img_width"] = width
            info["img_height"] = height
            info["img_color_mode"] = img.mode
            dpi = img.info.get("dpi")
            if dpi and isinstance(dpi, tuple):
                info["img_dpi"] = int(dpi[0])
    except Exception:
        return info
    return info


def extract_doc_metadata(path: str) -> Dict[str, Optional[str]]:
    info: Dict[str, Optional[str]] = {
        "doc_author": None,
        "doc_word_count": None,
        "doc_page_count": None,
    }
    try:
        doc = Document(path)
        cp = doc.core_properties
        info["doc_author"] = cp.author
        try:
            info["doc_word_count"] = int(cp.words) if cp.words else None
        except Exception:
            info["doc_word_count"] = None
        try:
            info["doc_page_count"] = int(cp.pages) if cp.pages else None
        except Exception:
            info["doc_page_count"] = None
    except Exception:
        return info
    return info
