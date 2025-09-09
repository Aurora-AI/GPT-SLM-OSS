"""Minimal Docling pipeline skeleton.

This implementation keeps external dependencies minimal and provides placeholders
for embedding and Qdrant indexing so tests can run with mocks.
"""
from __future__ import annotations

import hashlib
import json
import os
import uuid
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Tuple

from .models import Chunk


def _make_doc_id(source: str) -> str:
    return hashlib.sha1(source.encode("utf-8")).hexdigest()[:12]


def load_from_url(url: str) -> str:
    # Placeholder: in real implementation use httpx / requests and docling
    return f"Loaded content from {url}"


def load_from_b64(b64: str) -> str:
    # Placeholder: decode and detect mime
    # b64 is expected to be a base64 string; tests will pass a short placeholder.
    return f"decoded-{len(b64)}"


def to_markdown(text: str) -> str:
    # Placeholder normalization
    return text


def chunk_text(md: str, doc_id: str, max_chars: int = 1000) -> List[Chunk]:
    chunks: List[Chunk] = []
    words = md.split()
    cur = []
    order = 0
    for w in words:
        cur.append(w)
        if len(" ".join(cur)) > max_chars:
            txt = " ".join(cur)
            chunks.append(Chunk(id=str(uuid.uuid4()),
                          doc_id=doc_id, order=order, text=txt))
            order += 1
            cur = []
    if cur:
        txt = " ".join(cur)
        chunks.append(Chunk(id=str(uuid.uuid4()),
                      doc_id=doc_id, order=order, text=txt))
    return chunks


def embed_chunks(chunks: Iterable[Chunk]) -> List[List[float]]:
    # Placeholder deterministic vector based on text hash (for tests/mocks)
    vectors = []
    for c in chunks:
        h = int(hashlib.sha1(c.text.encode("utf-8")).hexdigest()[:8], 16)
        # simple pseudo-vector
        vectors.append([(h % 1000) / 1000.0])
    return vectors


# Simple file-based index fallback for local testing
_INDEX_DIR = os.environ.get("AURORA_INGEST_INDEX_DIR", "/tmp/aurora_ingest")


def index_qdrant(chunks: Iterable[Chunk], vectors: List[List[float]], collection: str = "aurora_docs") -> None:
    os.makedirs(_INDEX_DIR, exist_ok=True)
    path = os.path.join(_INDEX_DIR, f"{collection}.jsonl")
    with open(path, "a", encoding="utf-8") as fh:
        for c, v in zip(chunks, vectors):
            rec = {"id": c.id, "doc_id": c.doc_id,
                   "order": c.order, "text": c.text, "vector": v}
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def run_pipeline(source_url: Optional[str] = None, file_b64: Optional[str] = None) -> Tuple[str, int]:
    assert source_url or file_b64, "provide source_url or file_b64"
    if source_url:
        raw = load_from_url(source_url)
    else:
        # mypy-safe: file_b64 is not None here because of the assertion
        raw = load_from_b64(file_b64)  # type: ignore[arg-type]
    md = to_markdown(raw)
    doc_id = _make_doc_id(raw)
    chunks = chunk_text(md, doc_id)
    vectors = embed_chunks(chunks)
    index_qdrant(chunks, vectors)
    return doc_id, len(chunks)


# --- Backwards-compatible parsing API (DocQuality + parse_*) ---

# Thresholds configuráveis (reuse env vars if present)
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
    # best-effort: try to read text using existing run_pipeline helpers if available
    try:
        # If file exists, do a simple read as fallback
        text_all = ""
        pages = []
        page_count = 0
        try:
            with open(path, "rb") as f:
                raw = f.read()
                text_all = f"file-bytes-{len(raw)}"
                page_count = 1
                pages = [{"page_no": 1, "text": text_all}]
        except Exception:
            pass
        return {
            "doc_type": "pdf",
            "text": text_all,
            "pages": pages,
            "tables": [],
            "metadata": {
                "source_path": path,
                "page_count": page_count,
            },
        }
    except Exception:
        return {
            "doc_type": "pdf",
            "text": "",
            "pages": [],
            "tables": [],
            "metadata": {
                "source_path": path,
                "page_count": 0,
            },
        }


def assess_quality(doc: Dict[str, Any]) -> DocQuality:
    pages = doc.get("metadata", {}).get(
        "page_count") or len(doc.get("pages") or [])
    total_chars = len(doc.get("text") or "")
    avg = float(total_chars) / float(pages or 1)
    suspect = (avg < _MIN_CHARS_PER_PAGE) or (
        total_chars < _MIN_TOTAL_CHARS and pages >= 2
    )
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


__all__ = [
    "DocQuality",
    "assess_quality",
    "parse_pdf",
    "parse_docx",
    "parse_xlsx",
]
