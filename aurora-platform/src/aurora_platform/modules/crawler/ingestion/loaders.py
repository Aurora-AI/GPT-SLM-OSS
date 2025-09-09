from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional

from aurora_platform.ingest import docling_pipeline as dl


def _ocr_pdf_text_llmwhisperer(path: str) -> str:
    try:
        from llmwhisperer.ocr import ocr_pdf  # type: ignore
        return ocr_pdf(path) or ""
    except Exception:
        pass

    try:
        import pytesseract  # type: ignore
        from pdf2image import convert_from_path  # type: ignore
        pages = convert_from_path(path)
        texts: List[str] = []
        for img in pages:
            t = pytesseract.image_to_string(img) or ""
            texts.append(t)
        return "\n".join(texts)
    except Exception:
        return ""


def _extract_tables_pdfplumber(path: str) -> List[Dict[str, Any]]:
    try:
        import pdfplumber  # type: ignore
    except Exception:
        return []
    out: List[Dict[str, Any]] = []
    try:
        with pdfplumber.open(path) as pdf:
            for i, page in enumerate(pdf.pages, start=1):
                try:
                    tables = page.extract_tables() or []
                    for tb in tables:
                        norm = [[("" if c is None else str(c))
                                 for c in row] for row in tb]
                        out.append({"page_no": i, "table": norm})
                except Exception:
                    continue
    except Exception:
        return []
    return out


def _merge_results(
    base_doc: Dict[str, Any],
    ocr_text: Optional[str],
    tables: List[Dict[str, Any]]
) -> Dict[str, Any]:
    result = dict(base_doc)
    if ocr_text and len(ocr_text.strip()) > len(result.get("text", "").strip()):
        result["text"] = ocr_text
        pages = result.get("pages") or []
        if not pages:
            pages = [{"page_no": 1, "text": ocr_text}]
        else:
            pages = [{"page_no": 1, "text": ocr_text}]
        result["pages"] = pages

    result["tables"] = (result.get("tables") or []) + tables
    return result


def load_pdf(
    path: str,
    *,
    ocr_backend: Optional[Callable[[str], str]] = None,
    table_backend: Optional[Callable[[str], List[Dict[str, Any]]]] = None,
    force_ocr: bool = False
) -> Dict[str, Any]:
    doc, quality = dl.parse_pdf(path)  # type: ignore[attr-defined]
    do_ocr = force_ocr or quality.ocr_suspect
    ocr_text = ""
    if do_ocr:
        backend = ocr_backend or _ocr_pdf_text_llmwhisperer
        ocr_text = backend(path) or ""

    extract_tables = table_backend or _extract_tables_pdfplumber
    tables = extract_tables(path)

    return _merge_results(doc, ocr_text, tables)


def load_docx(path: str) -> Dict[str, Any]:
    return dl.parse_docx(path)  # type: ignore[attr-defined]


def load_xlsx(path: str) -> Dict[str, Any]:
    return dl.parse_xlsx(path)  # type: ignore[attr-defined]


# Public API
__all__ = [
    "load_pdf",
    "load_docx",
    "load_xlsx",
]
