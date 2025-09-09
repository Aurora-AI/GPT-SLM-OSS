from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Dict, List, Tuple

# Thresholds configuráveis
_MIN_CHARS_PER_PAGE = int(
    os.getenv("AURORA_DOC_QUAL_MIN_CHARS_PER_PAGE", "200"))
_MIN_TOTAL_CHARS = int(os.getenv("AURORA_DOC_QUAL_MIN_TOTAL", "500"))


@dataclass
class DocQuality:
    pages: int
    total_chars: int
    avg_chars_per_page: float
    ocr_suspect: bool
    reason: str


def _try_docling_parse_pdf(path: str) -> Dict[str, Any]:
    """
    Tenta usar Docling; se indisponível, usa extração simplificada como fallback.
    Retorna um dicionário canônico.
    """
    try:
        from docling.pipeline import DocumentConverter  # type: ignore
        converter = DocumentConverter()
        doc = converter.convert(path)  # doc-like
        pages = []
        text_chunks: List[str] = []
        page_count = 0
        for i, p in enumerate(getattr(doc, "pages", []), start=1):
            p_text = getattr(p, "text", "") or ""
            pages.append({"page_no": i, "text": p_text})
            text_chunks.append(p_text)
            page_count += 1
        text_all = "\n".join(text_chunks)
        return {
            "doc_type": "pdf",
            "text": text_all,
            "pages": pages,
            "tables": [],
            "metadata": {"source_path": path, "page_count": page_count},
        }
    except Exception:
        # Fallback: extração simples (PyPDF2) se disponível
        text_all = ""
        pages = []
        page_count = 0
        try:
            import PyPDF2  # type: ignore
            with open(path, "rb") as f:
                reader = PyPDF2.PdfReader(f)  # type: ignore
                page_count = len(reader.pages)
                for i, pg in enumerate(reader.pages, start=1):
                    t = pg.extract_text() or ""
                    pages.append({"page_no": i, "text": t})
                    text_all += (t + "\n")
        except Exception:
            pass
        return {
            "doc_type": "pdf",
            "text": text_all.strip(),
            "pages": pages,
            "tables": [],
            "metadata": {"source_path": path, "page_count": page_count},
        }


def assess_quality(doc: Dict[str, Any]) -> DocQuality:
    pages = doc.get("metadata", {}).get(
        "page_count") or len(doc.get("pages") or [])
    total_chars = len(doc.get("text") or "")
    avg = float(total_chars) / float(pages or 1)
    suspect = (avg < _MIN_CHARS_PER_PAGE) or (
        total_chars < _MIN_TOTAL_CHARS and pages >= 2)
    reason = []
    if avg < _MIN_CHARS_PER_PAGE:
        reason.append(f"avg_chars_pp<{_MIN_CHARS_PER_PAGE}")
    if total_chars < _MIN_TOTAL_CHARS and pages >= 2:
        reason.append(f"low_total<{_MIN_TOTAL_CHARS}")
    return DocQuality(
        pages=pages,
        total_chars=total_chars,
        avg_chars_per_page=avg,
        ocr_suspect=suspect,
        reason=";".join(reason),
    )


def parse_pdf(path: str) -> Tuple[Dict[str, Any], DocQuality]:
    doc = _try_docling_parse_pdf(path)
    q = assess_quality(doc)
    return doc, q


def parse_docx(path: str) -> Dict[str, Any]:
    return {
        "doc_type": "docx",
        "text": "",
        "pages": [],
        "tables": [],
        "metadata": {"source_path": path},
    }


def parse_xlsx(path: str) -> Dict[str, Any]:
    return {
        "doc_type": "xlsx",
        "text": "",
        "pages": [],
        "tables": [],
        "metadata": {"source_path": path},
    }


# Public API for this module
__all__ = [
    "parse_pdf",
    "assess_quality",
    "parse_docx",
    "parse_xlsx",
    "DocQuality",
]
