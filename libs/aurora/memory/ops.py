from __future__ import annotations

import glob
import json
import os
import time
from typing import Any, Dict, List

from aurora.memory.models import IngestedDocument
from aurora.memory.rag_pipeline import _CHUNKS_COLL, _DOCS_COLL, _EMB, _get_client, index_document

ISO = "%Y-%m-%dT%H:%M:%SZ"


def _now_iso() -> str:
    return time.strftime(ISO, time.gmtime())


# ------------ Backfill ------------
def backfill_from_dir(path: str, ext: str = "*.txt", source: str = "backfill") -> Dict[str, Any]:
    """Lê arquivos de texto/JSON e indexa como documentos.
    .txt: usa nome do arquivo como doc_id/title; .json: espera {doc_id,title,text,url,metadata}."""
    files = glob.glob(os.path.join(path, ext))
    count = 0
    for fp in files:
        try:
            if fp.lower().endswith(".json"):
                with open(fp, "r", encoding="utf-8") as f:
                    payload = json.load(f)
                doc = IngestedDocument(
                    doc_id=payload.get("doc_id") or os.path.basename(fp),
                    title=payload.get("title"),
                    text=payload.get("text") or "",
                    url=payload.get("url"),
                    metadata={**(payload.get("metadata") or {}), "source": source, "ingested_at": _now_iso()},
                )
            else:
                with open(fp, "r", encoding="utf-8") as f:
                    content = f.read()
                fn = os.path.splitext(os.path.basename(fp))[0]
                doc = IngestedDocument(
                    doc_id=fn,
                    title=fn,
                    text=content,
                    url=None,
                    metadata={"source": source, "ingested_at": _now_iso()},
                )
            if doc.text.strip():
                index_document(doc)
                count += 1
        except Exception:
            continue
    return {"ingested": count, "path": path}


# ------------ Snapshot/Restore (JSONL) ------------
def snapshot_to_jsonl(out_path: str) -> Dict[str, Any]:
    """Exporta pontos de DOCS e CHUNKS para um JSONL com payload + vetor."""
    dim = len(_EMB.embed(["a"])[0])
    docs = _get_client(_DOCS_COLL, dim)
    chks = _get_client(_CHUNKS_COLL, dim)

    def _dump_points(client, coll: str) -> List[Dict[str, Any]]:
        # Fallback in-memory: client expõe ._mem.points; com Qdrant real, fazemos busca abrangente
        pts: List[Dict[str, Any]] = []
        if hasattr(client, "_mem"):
            for p in client._mem.points:  # type: ignore[attr-defined]
                pts.append({"collection": coll, "id": p["id"], "vector": p["vector"], "payload": p.get("payload")})
        else:
            # Sem paginação (simplificado; suficiente p/ F4)
            res = client.search(query=[0.0] * dim, top_k=10000)  # "varredura" aproximada (fallback)
            for r in res:
                pts.append({"collection": coll, "id": r["id"], "vector": r.get("vector"), "payload": r.get("payload")})
        return pts

    items = _dump_points(docs, _DOCS_COLL) + _dump_points(chks, _CHUNKS_COLL)
    with open(out_path, "w", encoding="utf-8") as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False) + "\n")
    return {"written": len(items), "file": out_path}


def restore_from_jsonl(in_path: str) -> Dict[str, Any]:
    dim = len(_EMB.embed(["a"])[0])
    docs = _get_client(_DOCS_COLL, dim)
    chks = _get_client(_CHUNKS_COLL, dim)

    def _batch_upsert(items: List[Dict[str, Any]]) -> None:
        if not items:
            return
        ids = [i["id"] for i in items]
        vecs = [i.get("vector") or _EMB.embed([i.get("payload", {}).get("text", "")])[0] for i in items]
        payloads = [i.get("payload") or {} for i in items]
        # garante ingested_at
        for p in payloads:
            meta = p.get("metadata") or {}
            meta.setdefault("ingested_at", _now_iso())
            p["metadata"] = meta
        coll = items[0]["collection"]
        client = docs if coll == _DOCS_COLL else chks
        client.upsert(ids, vecs, payloads)

    buf: List[Dict[str, Any]] = []
    written = 0
    with open(in_path, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            buf.append(json.loads(line))
            if len(buf) >= 512:
                _batch_upsert(buf)
                written += len(buf)
                buf.clear()
    if buf:
        _batch_upsert(buf)
        written += len(buf)
    return {"restored": written, "file": in_path}


# ------------ Retenção (TTL) ------------
def retention_sweep(ttl_seconds: int = 30 * 24 * 3600) -> Dict[str, Any]:
    """Remove pontos com metadata.ingested_at mais antigo que TTL (apenas fallback in-memory).
    Em Qdrant real, este método pode ser substituído por delete por filtro (não implementado aqui)."""
    dim = len(_EMB.embed(["a"])[0])
    removed = 0
    now = time.time()

    for coll in (_DOCS_COLL, _CHUNKS_COLL):
        client = _get_client(coll, dim)
        if hasattr(client, "_mem"):
            new_points = []
            for p in client._mem.points:  # type: ignore[attr-defined]
                meta = (p.get("payload") or {}).get("metadata") or {}
                ts = meta.get("ingested_at")
                old = False
                try:
                    if ts:
                        t = time.strptime(ts, ISO)
                        old = (now - time.mktime(t)) > ttl_seconds
                except Exception:
                    pass
                if old:
                    removed += 1
                else:
                    new_points.append(p)
            client._mem.points = new_points  # type: ignore[attr-defined]
        else:
            # TODO: delete com filtro em Qdrant real (fora do escopo offline)
            pass
    return {"removed": removed, "ttl_seconds": ttl_seconds}
