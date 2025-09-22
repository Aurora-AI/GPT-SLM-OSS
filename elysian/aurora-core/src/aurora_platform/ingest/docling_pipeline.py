# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
import time
import uuid
from dataclasses import asdict, dataclass
from typing import Any, Dict, Iterable, List, Optional, Tuple
from urllib.parse import urlparse

import requests

from ..modules.crawler.ingestion.guards import assert_safe_blob
from ..modules.crawler.util.assets import save_asset, sha256_digest
from ..modules.crawler.util.observability import inc, timed
from .models import Chunk

try:
    from tiktoken import get_encoding  # optional, para divisão por tokens

    _enc = get_encoding("cl100k_base")
except Exception:  # pragma: no cover
    _enc = None

# Dependências locais
from aurora_platform.modules.crawler.ingestion.loaders import DoclingLoader, IngestedDocument


@dataclass
class Chunk:
    id: str
    content: str
    order: int
    doc_sha256: str
    source: str
    metadata: Dict[str, Any]


def _download_to_temp(url: str) -> str:
    """Suporta http(s):// e file://. Retorna caminho local."""
    parsed = urlparse(url)
    if parsed.scheme in ("http", "https"):
        r = requests.get(url, timeout=30)
        r.raise_for_status()
        suffix = os.path.splitext(parsed.path or ".bin")[1] or ".bin"
        fd, path = tempfile.mkstemp(suffix=suffix)
        with os.fdopen(fd, "wb") as f:
            f.write(r.content)
        return path
    elif parsed.scheme == "file":
        return parsed.path
    else:
        # Tratar como caminho local
        return url


def _token_len(text: str) -> int:
    if _enc is None:
        return max(1, len(text) // 4)  # aproxima por chars
    return len(_enc.encode(text))


def _split_text(text: str, max_tokens: int = 800, overlap_tokens: int = 80) -> List[str]:
    """Divisor simples por tokens com sobreposição."""
    if max_tokens <= 0:
        return [text]

    if _enc is None:
        # fallback por caracteres (~4 chars por token)
        approx = max_tokens * 4
        ov = overlap_tokens * 4
        chunks = []
        start = 0
        while start < len(text):
            end = min(len(text), start + approx)
            chunk = text[start:end]
            chunks.append(chunk)
            start = end - ov
            if start < 0:
                start = 0
            if end == len(text):
                break
        return chunks

    # caminho com tiktoken
    toks = _enc.encode(text)
    chunks = []
    start = 0
    while start < len(toks):
        end = min(len(toks), start + max_tokens)
        piece = _enc.decode(toks[start:end])
        chunks.append(piece)
        if end == len(toks):
            break
        start = max(0, end - overlap_tokens)
    return chunks


def _prepare_for_index(
    doc: IngestedDocument, max_tokens: int = 800, overlap_tokens: int = 80
) -> List[Chunk]:
    chunks = _split_text(doc.content, max_tokens=max_tokens, overlap_tokens=overlap_tokens)
    out: List[Chunk] = []
    for i, c in enumerate(chunks):
        cid = str(uuid.uuid4())
        meta = dict(doc.metadata)
        meta.update(
            {
                "chunk_index": i,
                "total_chunks": len(chunks),
            }
        )
        out.append(
            Chunk(
                id=cid,
                content=c,
                order=i,
                doc_sha256=doc.sha256,
                source=doc.source,
                metadata=meta,
            )
        )
    return out


def run_pipeline(
    input_path_or_url: str,
    *,
    max_tokens: int = 800,
    overlap_tokens: int = 80,
    extra_meta: Optional[Dict[str, Any]] = None,
) -> List[Chunk]:
    """
    Orquestra:
      1) download/normalização (Docling -> markdown)
      2) chunking
      3) preparação de metadados para index
    """
    local = _download_to_temp(input_path_or_url)
    loader = DoclingLoader(extra_meta=extra_meta or {"pipeline": "docling"})
    docs = loader.load(local, source=input_path_or_url)
    assert len(docs) == 1, "DoclingLoader deve retornar exatamente 1 documento markdown"
    chunks = _prepare_for_index(docs[0], max_tokens=max_tokens, overlap_tokens=overlap_tokens)
    return chunks


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(
        description="Pipeline Docling: URL/arquivo -> chunks markdown JSONL"
    )
    p.add_argument("input", help="URL http(s)://, file:// ou caminho local")
    p.add_argument("--max-tokens", type=int, default=800)
    p.add_argument("--overlap-tokens", type=int, default=80)
    p.add_argument("--out", default="-", help="Arquivo de saída (JSONL). '-' = stdout")

    args = p.parse_args(argv)

    chunks = run_pipeline(
        args.input,
        max_tokens=args.max_tokens,
        overlap_tokens=args.overlap_tokens,
    )

    def dump(fp):
        for ch in chunks:
            json.dump(asdict(ch), fp, ensure_ascii=False)
            fp.write("\n")

    if args.out == "-":
        dump(sys.stdout)
    else:
        with open(args.out, "w", encoding="utf-8") as f:
            dump(f)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
"""Docling pipeline facade used by the crawler.

Week 1 keeps the implementation intentionally lightweight while exposing the
APIs that the loader and pipeline rely on. Upcoming hardening work will swap the
placeholders with production integrations (Docling, OCR, Qdrant, etc.).
"""


try:  # Optional dependency, available in full environments
    from docling.pipeline import DocumentConverter  # type: ignore
except Exception:  # pragma: no cover - docling not installed in CI
    DocumentConverter = None  # type: ignore

try:  # pragma: no cover - PyPDF2 may be missing locally
    import PyPDF2  # type: ignore
except Exception:  # pragma: no cover
    PyPDF2 = None  # type: ignore


# ---------------------------------------------------------------------------
# Generic pipeline helpers (unchanged from the previous skeleton)
# ---------------------------------------------------------------------------


def _make_doc_id(source: str) -> str:
    return hashlib.sha1(source.encode("utf-8")).hexdigest()[:12]


def load_from_url(url: str) -> str:
    # Placeholder: in real implementation use httpx / requests and Docling
    return f"Loaded content from {url}"


def load_from_b64(b64: str) -> str:
    # Placeholder: decode and detect mime
    # b64 is expected to be a base64 string; tests will pass a short placeholder.
    return f"decoded-{len(b64)}"


def to_markdown(text: str) -> str:
    # Placeholder normalization
    return text


def chunk_text(md: str, doc_id: str, max_chars: int = 1000) -> List[Chunk]:
    # legacy helper adapted to current Chunk dataclass
    chunks: List[Chunk] = []
    words = md.split()
    cur = []
    order = 0
    for w in words:
        cur.append(w)
        if len(" ".join(cur)) > max_chars:
            txt = " ".join(cur)
            chunks.append(
                Chunk(
                    id=str(uuid.uuid4()),
                    content=txt,
                    order=order,
                    doc_sha256=doc_id,
                    source="",
                    metadata={},
                )
            )
            order += 1
            cur = []
    if cur:
        txt = " ".join(cur)
        chunks.append(
            Chunk(
                id=str(uuid.uuid4()),
                content=txt,
                order=order,
                doc_sha256=doc_id,
                source="",
                metadata={},
            )
        )
    return chunks


def embed_chunks(chunks: Iterable[Chunk]) -> List[List[float]]:
    # Placeholder deterministic vector based on content hash (for tests/mocks)
    vectors = []
    for c in chunks:
        h = int(hashlib.sha1(c.content.encode("utf-8")).hexdigest()[:8], 16)
        # simple pseudo-vector
        vectors.append([(h % 1000) / 1000.0])
    return vectors


# Simple file-based index fallback for local testing
_INDEX_DIR = os.environ.get("AURORA_INGEST_INDEX_DIR", "/tmp/aurora_ingest")


def index_qdrant(
    chunks: Iterable[Chunk], vectors: List[List[float]], collection: str = "aurora_docs"
) -> None:
    os.makedirs(_INDEX_DIR, exist_ok=True)
    path = os.path.join(_INDEX_DIR, f"{collection}.jsonl")
    with open(path, "a", encoding="utf-8") as fh:
        for c, v in zip(chunks, vectors):
            rec = {
                "id": c.id,
                "doc_id": c.doc_sha256,
                "order": c.order,
                "text": c.content,
                "vector": v,
            }
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def run_pipeline_legacy(
    source_url: Optional[str] = None, file_b64: Optional[str] = None
) -> Tuple[str, int]:
    """Legacy fallback pipeline kept for compatibility in this module.

    The newer pipeline used by the crawler is defined earlier and accepts
    tokenization parameters (max_tokens, overlap_tokens). Rename the old
    implementation to avoid a symbol clash that caused a TypeError when
    callers passed keyword args like `max_tokens`.
    """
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


# ---------------------------------------------------------------------------
# Backwards-compatible parsing API (DocQuality + parse_*)
# ---------------------------------------------------------------------------

# Thresholds configuráveis (reuse env vars if present)
_MIN_CHARS_PER_PAGE = int(os.getenv("AURORA_DOC_QUAL_MIN_CHARS_PER_PAGE", "200"))
_MIN_TOTAL_CHARS = int(os.getenv("AURORA_DOC_QUAL_MIN_TOTAL", "500"))


@dataclass
class DocQuality:
    pages: int
    total_chars: int
    avg_chars_per_page: float
    ocr_suspect: bool
    reason: str


def _try_docling_parse_pdf(path: str) -> Dict[str, Any]:
    """Best-effort parsing using Docling with graceful fallbacks."""

    # Primary path: Docling (if installed)
    if DocumentConverter is not None:  # pragma: no branch - simple guard
        try:
            converter = DocumentConverter()  # type: ignore[call-arg]
            doc = converter.convert(path)
            pages: List[Dict[str, Any]] = []
            text_chunks: List[str] = []
            page_count = 0
            for i, page in enumerate(getattr(doc, "pages", []), start=1):
                p_text = getattr(page, "text", "") or ""
                pages.append({"page_no": i, "text": p_text})
                text_chunks.append(p_text)
                page_count += 1
            text_all = "\n".join(text_chunks)
            return {
                "doc_type": "pdf",
                "text": text_all,
                "pages": pages,
                "tables": [],
                "metadata": {"source_path": path, "page_count": page_count, "engine": "docling"},
            }
        except Exception:
            # Fall through to the PyPDF2/simple fallback
            pass

    # Secondary path: PyPDF2 (commonly available pure-python fallback)
    text_all = ""
    pages = []
    page_count = 0
    if PyPDF2 is not None:
        try:
            with open(path, "rb") as f:
                reader = PyPDF2.PdfReader(f)  # type: ignore[attr-defined]
                page_count = len(reader.pages)
                for i, pg in enumerate(reader.pages, start=1):
                    try:
                        p_text = pg.extract_text() or ""
                    except Exception:
                        p_text = ""
                    pages.append({"page_no": i, "text": p_text})
                    text_all += p_text + "\n"
        except Exception:
            text_all = ""
            pages = []
            page_count = 0

    # Last resort: expose deterministic string so downstream stages keep working
    if not text_all:
        try:
            with open(path, "rb") as f:
                raw = f.read()
            text_all = f"file-bytes-{len(raw)}"
            if not page_count:
                page_count = 1
                pages = [{"page_no": 1, "text": text_all}]
        except Exception:
            text_all = ""
            pages = []
            page_count = 0

    return {
        "doc_type": "pdf",
        "text": text_all.strip(),
        "pages": pages,
        "tables": [],
        "metadata": {
            "source_path": path,
            "page_count": page_count,
            "engine": "fallback",
        },
    }


def assess_quality(doc: Dict[str, Any]) -> DocQuality:
    pages = doc.get("metadata", {}).get("page_count") or len(doc.get("pages") or [])
    total_chars = len(doc.get("text") or "")
    avg = float(total_chars) / float(pages or 1)
    suspect = (avg < _MIN_CHARS_PER_PAGE) or (total_chars < _MIN_TOTAL_CHARS and pages >= 2)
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


@timed("docling.render_csv")
def render_csv(rows: List[List[str]]) -> bytes:
    import csv
    import io

    buf = io.StringIO()
    writer = csv.writer(buf)
    for row in rows:
        writer.writerow([cell if cell is not None else "" for cell in row])
    return buf.getvalue().encode("utf-8")


def _derive_table_rows(text: str) -> List[List[str]]:
    rows: List[List[str]] = []
    for line in text.splitlines():
        if not line.strip():
            continue
        if "," in line:
            rows.append([part.strip() for part in line.split(",")])
        elif "\t" in line:
            rows.append([part.strip() for part in line.split("\t")])
    if not rows and text.strip():
        digest = sha256_digest(text.encode("utf-8"))
        rows = [[digest, str(len(text))]]
    return rows


@timed("docling.extract")
def extract_with_docling(
    pdf_bytes: bytes, *, emit_assets: bool = True, emit_tables_csv: bool = True
) -> Dict[str, Any]:
    import tempfile

    detected = assert_safe_blob(pdf_bytes, {"application/pdf"})
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(pdf_bytes)
        tmp_path = tmp.name
    try:
        doc, quality = parse_pdf(tmp_path)
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass

    text_md = doc.get("text", "") or ""
    tables: List[Dict[str, Any]] = []
    assets: List[Dict[str, Any]] = []

    if emit_tables_csv:
        rows = _derive_table_rows(text_md)
        if rows:
            csv_bytes = render_csv(rows)
            name, path = save_asset(csv_bytes, mime="text/csv")
            tables.append(
                {
                    "csv_path": path,
                    "rows": len(rows),
                    "cols": len(rows[0]) if rows else 0,
                    "bbox": None,
                    "sha256": sha256_digest(csv_bytes),
                }
            )
            inc("docling.tables")

    if emit_assets:
        name, path = save_asset(pdf_bytes, mime="application/pdf")
        assets.append({"name": name, "path": path, "sha256": sha256_digest(pdf_bytes)})
        inc("docling.assets")

    metadata = doc.get("metadata", {}).copy()
    metadata.setdefault("quality", getattr(quality, "__dict__", {}))
    if detected:
        metadata.setdefault("detected_mime", detected)

    tables.sort(key=lambda t: (t.get("sha256"), t.get("rows", 0), t.get("cols", 0)))
    assets.sort(key=lambda a: a.get("sha256"))

    return {
        "text_md": text_md,
        "tables": tables,
        "assets": assets,
        "metadata": metadata,
    }


__all__ = [
    "DocQuality",
    "assess_quality",
    "parse_pdf",
    "parse_docx",
    "parse_xlsx",
    "extract_with_docling",
    "render_csv",
]
