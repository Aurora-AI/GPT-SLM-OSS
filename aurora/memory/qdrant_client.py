import os
from types import SimpleNamespace
from typing import Optional, Dict, Any, List
import numpy as np

try:
    from qdrant_client import QdrantClient
    from qdrant_client.http.models import VectorParams, Distance
    HAS_QDRANT = True
except Exception:
    QdrantClient = None
    VectorParams = None
    Distance = None
    HAS_QDRANT = False

from .embeddings import _EMBED_DIM_DEFAULT

QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY", "") or None

COL_DOCS = "aurora_docs"
COL_CHUNKS = "aurora_chunks"


class _DummyClient:
    def __init__(self):
        self._cols: Dict[str, Dict[str, Any]] = {}

    def get_collections(self):
        class C:
            def __init__(self, cols):
                self.collections = [SimpleNamespace(
                    name=n) for n in cols.keys()]
        return C(self._cols)

    def recreate_collection(self, collection_name: str, vectors_config: Optional[Any] = None):
        self._cols[collection_name] = {
            "ids": [], "vectors": [], "payloads": []}

    def create_payload_index(self, collection_name: str, field_name: str, field_schema: Dict[str, Any]):
        return

    def upsert(self, collection_name: str, points: List[Any]):
        col = self._cols.setdefault(
            collection_name, {"ids": [], "vectors": [], "payloads": []})
        for p in points:
            pid = getattr(p, "id", None) or (
                p.get("id") if isinstance(p, dict) else None)
            vec = getattr(p, "vector", None) or (
                p.get("vector") if isinstance(p, dict) else None)
            payload = getattr(p, "payload", None) or (
                p.get("payload") if isinstance(p, dict) else None)
            if pid is None:
                continue
            col["ids"].append(pid)
            col["vectors"].append(np.array(vec, dtype="float32"))
            col["payloads"].append(payload)

    def scroll(self, collection_name: str, scroll_filter: Optional[Any] = None, limit: int = 100):
        res = []
        col = self._cols.get(
            collection_name, {"ids": [], "vectors": [], "payloads": []})
        for payload in col["payloads"]:
            match = True
            if scroll_filter is not None:
                try:
                    must = getattr(scroll_filter, "must", [])
                    for cond in must:
                        key = getattr(cond, "key", None)
                        mv = getattr(cond, "match", None)
                        if key and mv:
                            val = getattr(mv, "value", None)
                            if payload.get(key) != val:
                                match = False
                except Exception:
                    match = True
            if match:
                res.append(payload)
                if len(res) >= limit:
                    break
        return res

    def search(self, collection_name: str, query_vector, limit=10, with_payload=True, score_threshold: Optional[float] = None):
        col = self._cols.get(
            collection_name, {"ids": [], "vectors": [], "payloads": []})
        q = np.array(query_vector, dtype="float32")
        out = []
        for vec, payload in zip(col["vectors"], col["payloads"]):
            if np.linalg.norm(vec) == 0 or np.linalg.norm(q) == 0:
                score = 0.0
            else:
                score = float(np.dot(q, vec) /
                              (np.linalg.norm(q) * np.linalg.norm(vec)))
            if score_threshold is None or score >= score_threshold:
                out.append(SimpleNamespace(score=score, payload=payload))
        out = sorted(out, key=lambda x: x.score, reverse=True)[:limit]
        return out


_GLOBAL_DUMMY = _DummyClient()


def get_qdrant():
    if HAS_QDRANT:
        return QdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY)
    return _GLOBAL_DUMMY


def ensure_collections():
    client = get_qdrant()
    existing = [c.name for c in client.get_collections().collections]
    for name in (COL_DOCS, COL_CHUNKS):
        if name not in existing:
            try:
                if HAS_QDRANT and VectorParams is not None and Distance is not None:
                    client.recreate_collection(
                        collection_name=name,
                        vectors_config=VectorParams(
                            size=_EMBED_DIM_DEFAULT, distance=Distance.COSINE),
                    )
                else:
                    client.recreate_collection(collection_name=name)
            except Exception:
                try:
                    client.recreate_collection(collection_name=name)
                except Exception:
                    pass
    try:
        client.create_payload_index(
            COL_DOCS, field_name="text", field_schema={"type": "text"})
    except Exception:
        pass
    try:
        client.create_payload_index(
            COL_CHUNKS, field_name="text", field_schema={"type": "text"})
    except Exception:
        pass


def upsert_points(collection: str, ids: List[str], vectors, payloads: List[Dict[str, Any]]):
    client = get_qdrant()
    if HAS_QDRANT:
        try:
            from qdrant_client.http.models import PointStruct
            points = [PointStruct(id=ids[i], vector=vectors[i].tolist(
            ), payload=payloads[i]) for i in range(len(ids))]
            client.upsert(collection_name=collection, points=points)
            return
        except Exception:
            pass
    points = []
    for i in range(len(ids)):
        points.append({"id": ids[i], "vector": vectors[i].tolist() if hasattr(
            vectors[i], "tolist") else list(vectors[i]), "payload": payloads[i]})
    try:
        client.upsert(collection_name=collection, points=points)
    except Exception:
        return
