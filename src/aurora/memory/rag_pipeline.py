from __future__ import annotations
import math
import uuid
from typing import Dict, List, Tuple, Any

from .models import IngestedDocument, AskRequest, RetrievedChunk, AskResponse
from .embeddings import embed_texts
from .qdrant_client import get_qdrant, ensure_collections, COL_DOCS, COL_CHUNKS, upsert_points

MAX_CHUNK_CHARS = 1500
CHUNK_OVERLAP = 150


def _split_chunks(text: str) -> List[str]:
    chunks = []
    i = 0
    n = len(text)
    while i < n:
        end = min(n, i + MAX_CHUNK_CHARS)
        chunks.append(text[i:end])
        i = end - CHUNK_OVERLAP if end - CHUNK_OVERLAP > i else end
    return chunks


def index_document(doc: IngestedDocument) -> None:
    ensure_collections()
    # 1) index resumido (document-level)
    summary_text = (doc.title or "") + "\n" + \
        (doc.text[:2000] if doc.text else "")
    doc_vec = embed_texts([summary_text])[0]
    payload = {
        "doc_id": doc.doc_id,
        "title": doc.title,
        "url": doc.url,
        "text": doc.text,
        "metadata": doc.metadata,
        "level": "document",
    }
    upsert_points(COL_DOCS, [doc.doc_id], [doc_vec], [payload])


def _ensure_chunked(doc_payload: Dict[str, Any]) -> None:
    """Se o doc ainda não tiver chunks, cria sob demanda."""
    client = get_qdrant()
    doc_id = doc_payload["doc_id"]
    # Verifica se já existem chunks
    try:
        existing = client.scroll(
            collection_name=COL_CHUNKS,
            scroll_filter=None,
            limit=1
        )
        # dummy scroll returns payloads list; check presence
        if existing:
            for p in existing:
                if p.get("doc_id") == doc_id or (hasattr(p, "get") and p.get("doc_id") == doc_id):
                    return
    except Exception:
        pass

    text = doc_payload.get("text") or ""
    if not text.strip():
        return
    parts = _split_chunks(text)
    vecs = embed_texts(parts)

    ids = [f"{doc_id}::{i}" for i in range(len(parts))]
    payloads = []
    for i, part in enumerate(parts):
        payloads.append({
            "doc_id": doc_id,
            "chunk_id": ids[i],
            "text": part,
            "title": doc_payload.get("title"),
            "url": doc_payload.get("url"),
            "metadata": doc_payload.get("metadata", {}),
            "level": "chunk",
            "order": i
        })
    upsert_points(COL_CHUNKS, ids, vecs, payloads)


def ask(req: AskRequest) -> AskResponse:
    ensure_collections()
    client = get_qdrant()
    # Busca 1 — nível documento (semântica + filtro textual opcional)
    qvec = embed_texts([req.query])[0]

    try:
        doc_hits = client.search(
            collection_name=COL_DOCS,
            query_vector=qvec.tolist(),
            limit=max(10, req.k * 2),
            with_payload=True,
            score_threshold=req.score_threshold,
        )
    except Exception:
        # fallback: empty
        doc_hits = []

    # Se algum doc relevante, chunk on demand e depois buscar nos chunks
    selected_docs: List[Dict[str, Any]] = []
    for h in doc_hits:
        p = h.payload if hasattr(h, "payload") else h
        selected_docs.append(p)
    for d in selected_docs:
        _ensure_chunked(d)

    # Busca 2 — nível chunk
    try:
        chunk_hits = client.search(
            collection_name=COL_CHUNKS,
            query_vector=qvec.tolist(),
            limit=req.k,
            with_payload=True,
            score_threshold=req.score_threshold,
        )
    except Exception:
        chunk_hits = []

    results = []
    for h in chunk_hits:
        p = h.payload if hasattr(h, "payload") else h
        # ensure keys exist
        results.append(RetrievedChunk(
            doc_id=p.get("doc_id") if isinstance(
                p, dict) else getattr(p, "doc_id", ""),
            chunk_id=p.get("chunk_id") if isinstance(
                p, dict) else getattr(p, "chunk_id", ""),
            text=p.get("text") if isinstance(
                p, dict) else getattr(p, "text", ""),
            score=float(h.score) if hasattr(h, "score") else float(0.0),
            title=p.get("title") if isinstance(
                p, dict) else getattr(p, "title", None),
            url=p.get("url") if isinstance(
                p, dict) else getattr(p, "url", None),
            metadata=p.get("metadata") if isinstance(
                p, dict) else getattr(p, "metadata", {}),
        ))
    return AskResponse(query=req.query, results=results)
