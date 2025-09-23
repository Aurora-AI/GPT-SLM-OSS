# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import hashlib
import os
import tempfile
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any, Callable

try:
    # docling é opcional, mas recomendado. A OS instala.
    from docling.document_converter import DocumentConverter
except Exception:  # pragma: no cover
    DocumentConverter = None  # type: ignore


@dataclass
class IngestedDocument:
    """Documento normalizado mínimo usado pelo pipeline de indexação."""

    content: str
    mime_type: str
    source: str
    metadata: dict[str, Any]

    @property
    def sha256(self) -> str:
        h = hashlib.sha256()
        h.update(self.content.encode("utf-8", errors="ignore"))
        return h.hexdigest()


def _detect_mime(path_or_ext: str) -> str:
    p = path_or_ext.lower()
    if p.endswith(".pdf"):
        return "application/pdf"
    if p.endswith((".docx", ".doc")):
        return "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    if p.endswith((".html", ".htm")):
        return "text/html"
    if p.endswith((".md", ".markdown")):
        return "text/markdown"
    if p.endswith(".txt"):
        return "text/plain"
    return "application/octet-stream"


# Note: avoid importing aurora_platform.ingest at module import time to
# prevent circular imports with the ingest.pipeline module. Local imports
# are performed inside methods that need them.


# ---------------------------------------------------------------------------
# Helpers (kept intentionally light so Week 2 can plug real OCR/table engines)
# ---------------------------------------------------------------------------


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


def _extract_tables_pdfplumber(path: str) -> list[dict[str, Any]]:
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
                        norm = [[("" if c is None else str(c)) for c in row] for row in tb]
                        out.append({"page_no": i, "table": norm})
                except Exception:
                    continue
    except Exception:
        return []
    return out


def _merge_results(
    base_doc: dict[str, Any], ocr_text: str | None, tables: list[dict[str, Any]]
) -> dict[str, Any]:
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


class DoclingLoader:
    """Shim that delegates to ``aurora_platform.ingest.docling_pipeline``.

    Week 1 keeps the implementation intentionally thin; the loader
    orchestrates Docling parsing with optional OCR/table enrichment while we
    finish the hardening work in the following weeks.
    """

    AVAILABLE = True  # Docling itself may be optional; fallbacks keep the API usable

    def __init__(
        self,
        *,
        ocr_backend: Callable[[str], str] | None = None,
        table_backend: Callable[[str], list[dict[str, Any]]] | None = None,
        extra_meta: dict[str, Any] | None = None,
    ) -> None:
        self._ocr_backend = ocr_backend or _ocr_pdf_text_llmwhisperer
        self._table_backend = table_backend or _extract_tables_pdfplumber
        self.extra_meta = extra_meta or {}

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def load(
        self,
        *args,
        source: str | None = None,
        content_type: str | None = None,
        force_ocr: bool = False,
    ) -> list[IngestedDocument]:
        """Load a document and return a list of IngestedDocument.

        Supports two calling styles for backwards compatibility:
          - load(path, source=original_url)
          - load(source=path_or_url)
        """
        # Determine the path argument: positional first, else the `source` kwarg
        path = args[0] if len(args) else source
        if not path:
            raise ValueError("source/path must be provided")

        ctype = (content_type or "").lower()
        if "pdf" in ctype or path.lower().endswith(".pdf"):
            parsed = self.load_pdf(source=path, force_ocr=force_ocr)
            text = parsed.get("text", "")
        elif "docx" in ctype or path.lower().endswith(".docx"):
            parsed = self.load_docx(path)
            text = parsed.get("text", "")
        elif "xlsx" in ctype or path.lower().endswith(".xlsx"):
            parsed = self.load_xlsx(path)
            text = parsed.get("text", "")
        else:
            # If not a known binary type, try to read the file as text/HTML/MD
            try:
                p = path
                # accept file:// URIs
                if p.startswith("file://"):
                    from urllib.parse import urlparse

                    p = urlparse(p).path
                with open(p, "r", encoding="utf-8") as fh:
                    text = fh.read()
                meta = {"loader": "docling", "mime_type": _detect_mime(p)}
                meta.update(self.extra_meta)
                ing = IngestedDocument(
                    content=text or "",
                    mime_type=_detect_mime(p),
                    source=source or path,
                    metadata=meta,
                )
                return [ing]
            except Exception:
                raise ValueError(f"DoclingLoader does not support content type: {content_type!r}")

        meta = dict(parsed.get("metadata", {}))
        meta.update(self.extra_meta)
        ing = IngestedDocument(
            content=text or "", mime_type=_detect_mime(path), source=source or path, metadata=meta
        )
        return [ing]

    # Individual helpers stay backwards-compatible with the functional API
    def load_pdf(
        self,
        *,
        source: str,
        force_ocr: bool = False,
        ocr_backend: Callable[[str], str] | None = None,
        table_backend: Callable[[str], list[dict[str, Any]]] | None = None,
    ) -> dict[str, Any]:
        # local import to avoid circular imports at module import time
        from aurora_platform.ingest import docling_pipeline as dl

        doc, quality = dl.parse_pdf(source)
        do_ocr = force_ocr or quality.ocr_suspect
        backend = ocr_backend or self._ocr_backend
        table_fn = table_backend or self._table_backend
        ocr_text = backend(source) if do_ocr else ""
        tables = table_fn(source)
        merged = _merge_results(doc, ocr_text, tables)
        merged.setdefault("metadata", {})
        merged["metadata"].setdefault("quality", quality.__dict__)
        return merged

    def load_docx(self, source: str) -> dict[str, Any]:
        # Try to use python-docx to extract paragraphs as a simple markdown/plaintext
        try:
            import docx as _docx  # type: ignore

            with open(source, "rb") as handle:
                # python-docx accepts a path, so write to a temp file
                with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as tmp:
                    tmp.write(handle.read())
                    tmp_path = tmp.name
            try:
                d = _docx.Document(tmp_path)
                paragraphs = [p.text for p in d.paragraphs if (p.text or "").strip()]
                text_md = "\n\n".join(paragraphs)
            finally:
                try:
                    os.unlink(tmp_path)
                except Exception:
                    pass
            assets = []
            return {"text": text_md or "", "metadata": {"schema_version": "0.1"}, "assets": assets}
        except Exception:
            # Last resort: return deterministic placeholder so downstream keeps working
            try:
                with open(source, "rb") as f:
                    raw = f.read()
                text_md = f"file-bytes-{len(raw)}"
                return {"text": text_md, "metadata": {"schema_version": "0.1"}, "assets": []}
            except Exception:
                return {"text": "", "metadata": {"schema_version": "0.1"}, "assets": []}

    def load_xlsx(self, source: str) -> dict[str, Any]:
        from aurora_platform.ingest import docling_pipeline as dl

        return dl.parse_xlsx(source)


# Module-level helpers retained for compatibility with existing imports


def load_pdf(
    path: str,
    *,
    ocr_backend: Callable[[str], str] | None = None,
    table_backend: Callable[[str], list[dict[str, Any]]] | None = None,
    force_ocr: bool = False,
) -> dict[str, Any]:
    loader = DoclingLoader(ocr_backend=ocr_backend, table_backend=table_backend)
    return loader.load_pdf(
        source=path, force_ocr=force_ocr, ocr_backend=ocr_backend, table_backend=table_backend
    )


def load_docx(path: str) -> dict[str, Any]:
    loader = DoclingLoader()
    return loader.load_docx(path)


def load_xlsx(path: str) -> dict[str, Any]:
    loader = DoclingLoader()
    return loader.load_xlsx(path)


__all__ = [
    "DoclingLoader",
    "load_pdf",
    "load_docx",
    "load_xlsx",
]
