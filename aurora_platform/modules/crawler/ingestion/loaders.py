from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional

from aurora_platform.ingest import docling_pipeline as dl


def _merge_results(
    base_doc: Dict[str, Any],
    ocr_text: Optional[str],
    tables: List[Dict[str, Any]],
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
    force_ocr: bool = False,
) -> Dict[str, Any]:
    doc, quality = dl.parse_pdf(path)
    do_ocr = force_ocr or getattr(quality, "ocr_suspect", False)
    ocr_text = ""
    if do_ocr:
        backend = ocr_backend or (lambda p: "")
        ocr_text = backend(path) or ""

    extract_tables = table_backend or (lambda p: [])
    tables = extract_tables(path)

    return _merge_results(doc, ocr_text, tables)


def load_docx(path: str) -> Dict[str, Any]:
    return dl.parse_docx(path)


def load_xlsx(path: str) -> Dict[str, Any]:
    return dl.parse_xlsx(path)


__all__ = ["load_pdf", "load_docx", "load_xlsx"]


class DoclingLoader:
    """Compatibility shim used by tests and some scripts.

    Exposes the attributes the codebase expects: `AVAILABLE` and `load`.
    When docling parsing isn't available this remains a thin wrapper that
    delegates to the existing `load_pdf` implementation so smoke tests can
    import and exercise a minimal codepath.
    """

    AVAILABLE = False

    @staticmethod
    def load(path: str, *args: Any, **kwargs: Any) -> Dict[str, Any]:
        # Delegate to the module-level loaders which already implement
        # parsing with fallbacks (docling -> pyPDF2 -> OCR etc.).
        return load_pdf(path, *args, **kwargs)


__all__ += ["DoclingLoader"]
