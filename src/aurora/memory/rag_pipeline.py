from __future__ import annotations

import os
import re
import time
from typing import Any, Dict, List, Tuple

from aurora.memory.embeddings import EmbeddingsBackend
from aurora.memory.models import AskRequest, AskResponse, IngestedDocument, RetrievedChunk
from aurora.memory.qdrant_client import AuroraVectorClient
from aurora.memory.reranker import RerankerBackend
from aurora.obs.metrics import Timer, inc_chunks, inc_docs, inc_request, observe_total

_EMB_MODEL = os.getenv("AURORA_EMBED_MODEL") or None
_QDRANT_URL = os.getenv("QDRANT_URL") or None

_DOCS_COLL = "aurora_docs"
_CHUNKS_COLL = "aurora_chunks"

# singletons "preguiçosos"
_EMB = EmbeddingsBackend(model_name=_EMB_MODEL)
_RERANK = RerankerBackend()  # usa modelo default quando disponível


_CLIENTS: Dict[Tuple[str, int], AuroraVectorClient] = {}


def _get_client(collection: str, dim: int) -> AuroraVectorClient:
    key = (collection, dim)
    if key not in _CLIENTS:
        _CLIENTS[key] = AuroraVectorClient(dim=dim, url=_QDRANT_URL, collection=collection)
    return _CLIENTS[key]


def _split_chunks(text: str, max_chars: int = 1500, overlap: int = 150) -> List[str]:
    chunks = []
    i = 0
    n = len(text)
    while i < n:
        end = min(n, i + max_chars)
        chunks.append(text[i:end])
        i = end - overlap if end - overlap > i else end
    return chunks


def index_document(doc: IngestedDocument) -> None:
    summary_text = (doc.title or "") + "\n" + (doc.text[:2000] if doc.text else "")
    vec = _EMB.embed([summary_text])[0]
    dim = len(vec)
    client = _get_client(_DOCS_COLL, dim)
    payload = {
        "doc_id": doc.doc_id,
        "title": doc.title,
        "url": doc.url,
        "text": doc.text,
        "metadata": {
            **(doc.metadata or {}),
            "ingested_at": (doc.metadata.get("ingested_at") if doc.metadata else None)
            or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        },
        "level": "document",
    }
    client.upsert([doc.doc_id], [vec], [payload])


def _ensure_chunked(doc_payload: Dict[str, Any]) -> None:
    # estratégia simples: tentar buscar 1 chunk pelo doc_id; se vazio, (re)criar
    text = doc_payload.get("text") or ""
    if not text.strip():
        return

    parts = _split_chunks(text)
    if not parts:
        return

    vecs = _EMB.embed(parts)
    dim = len(vecs[0])
    client = _get_client(_CHUNKS_COLL, dim)

    # Heurística: se já houver ~1 chunk para o doc_id, assume chunked
    probe = client.search(query=vecs[0], top_k=1)  # usa o primeiro vetor só para "forçar" acesso
    already = False
    for hit in probe:
        p = hit.get("payload") or {}
        if p.get("doc_id") == doc_payload.get("doc_id"):
            already = True
            break
    if already:
        return

    ids = []
    payloads = []
    for i, part in enumerate(parts):
        ids.append(f"{doc_payload['doc_id']}::{i}")
        payloads.append(
            {
                "doc_id": doc_payload["doc_id"],
                "chunk_id": ids[-1],
                "text": part,
                "title": doc_payload.get("title"),
                "url": doc_payload.get("url"),
                "metadata": doc_payload.get("metadata", {}),
                "level": "chunk",
                "order": i,
            }
        )
    client.upsert(ids, vecs, payloads)


def _apply_filters(payloads: List[Dict[str, Any]], filters: Dict[str, Any]) -> List[Dict[str, Any]]:
    if not filters:
        return payloads
    out = []
    for p in payloads:
        meta = p.get("metadata") or {}
        ok = True
        for k, v in filters.items():
            if meta.get(k) != v:
                ok = False
                break
        if ok:
            out.append(p)
    return out


def _make_highlights(query: str, text: str, max_terms: int = 3) -> List[Dict[str, Any]]:
    terms = [t for t in re.findall(r"\w+", query.lower()) if len(t) > 3]
    uniq: List[str] = []
    for t in terms:
        if t not in uniq:
            uniq.append(t)
    uniq = uniq[:max_terms]
    highlights: List[Dict[str, Any]] = []
    lower = text.lower()
    for t in uniq:
        idxs = []
        start = 0
        while True:
            i = lower.find(t, start)
            if i == -1:
                break
            idxs.append(i)
            start = i + 1
        highlights.append({"term": t, "positions": idxs})
    return highlights


def ask(req: AskRequest) -> AskResponse:
    t0 = time.perf_counter()
    status = "ok"
    try:
        # 1) busca em nível documento
        with Timer("embed"):
            q_vec = _EMB.embed([req.query])[0]
        dim = len(q_vec)
        doc_client = _get_client(_DOCS_COLL, dim)
        with Timer("doc_search"):
            doc_hits = doc_client.search(query=q_vec, top_k=max(10, req.k * 2))

        # Filtra payloads válidos
        selected_docs: List[Dict[str, Any]] = []
        for h in doc_hits:
            p = h.get("payload") or {}
            if p.get("doc_id") and (p.get("text") or ""):
                selected_docs.append(p)
        inc_docs(len(selected_docs))

        # 2) chunk-on-demand
        with Timer("ensure_chunked"):
            for d in selected_docs:
                _ensure_chunked(d)

        # 3) busca em nível chunk
        chunk_client = _get_client(_CHUNKS_COLL, dim)
        with Timer("chunk_search"):
            chunk_hits = chunk_client.search(query=q_vec, top_k=max(req.k * 4, 20))
        chunk_payloads = [h.get("payload") or {} for h in chunk_hits]
        chunk_payloads = _apply_filters(chunk_payloads, req.filters)

        # 4) rerank
        passages = [p.get("text", "") for p in chunk_payloads]
        with Timer("rerank"):
            rerank_scores = _RERANK.score(req.query, passages) if passages else []
        vector_scores = [float(h.get("score", 0.0)) for h in chunk_hits]

        idxs = list(range(len(chunk_payloads)))
        idxs.sort(
            key=lambda i: (
                rerank_scores[i] if i < len(rerank_scores) else 0.0,
                vector_scores[i] if i < len(vector_scores) else 0.0,
            ),
            reverse=True,
        )

        results: List[RetrievedChunk] = []
        for i in idxs[: req.k]:
            p = chunk_payloads[i]
            results.append(
                RetrievedChunk(
                    doc_id=p.get("doc_id"),
                    chunk_id=p.get("chunk_id") or "na",
                    text=p.get("text") or "",
                    score=float(vector_scores[i] if i < len(vector_scores) else 0.0),
                    title=p.get("title"),
                    url=p.get("url"),
                    metadata=p.get("metadata") or {},
                    score_vector=float(vector_scores[i] if i < len(vector_scores) else 0.0),
                    score_rerank=float(rerank_scores[i] if i < len(rerank_scores) else 0.0),
                    highlights=_make_highlights(req.query, p.get("text") or ""),
                )
            )
        inc_chunks(len(results))
        return AskResponse(query=req.query, results=results)
    except Exception:
        status = "error"
        raise
    finally:
        observe_total(time.perf_counter() - t0)
        inc_request(status)
