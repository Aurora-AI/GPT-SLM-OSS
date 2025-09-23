# pyright: reportMissingImports=false
from __future__ import annotations

from typing import Any, Dict, List, Optional

try:
    import numpy as np  # type: ignore
except Exception:
    np = None  # type: ignore

try:
    from qdrant_client import QdrantClient as _QdrantClient  # type: ignore
    from qdrant_client.http.models import Distance, PointStruct, VectorParams  # type: ignore
except Exception:
    _QdrantClient = None  # type: ignore


class _InMemoryStore:
    def __init__(self, dim: int):
        self.dim = dim
        self.points: List[Dict[str, Any]] = []

    def upsert(self, points: List[Dict[str, Any]]) -> None:
        self.points.extend(points)

    def search(self, query: List[float], top_k: int = 5) -> List[Dict[str, Any]]:
        def score(v: List[float]) -> float:
            if np is not None:
                a = np.array(query)
                b = np.array(v)
                denom = float((np.linalg.norm(a) * np.linalg.norm(b)) or 1.0)
                return float(a.dot(b) / denom)
            # fallback sem numpy
            import math

            dot = sum(x * y for x, y in zip(query, v))
            na = math.sqrt(sum(x * x for x in query)) or 1.0
            nb = math.sqrt(sum(x * x for x in v)) or 1.0
            return dot / (na * nb)

        ranked = sorted(self.points, key=lambda p: score(p["vector"]), reverse=True)
        return [{"id": p["id"], "payload": p.get("payload"), "score": score(p["vector"])} for p in ranked[:top_k]]


class AuroraVectorClient:
    def __init__(self, dim: int, url: Optional[str] = None, collection: str = "aurora_docs"):
        self.dim = dim
        self.collection = collection
        self._client = None
        self._mem = _InMemoryStore(dim)

        if _QdrantClient and url:
            try:
                c = _QdrantClient(url=url)
                # cria/garante coleção
                try:
                    c.get_collection(collection_name=collection)
                except Exception:
                    c.create_collection(
                        collection_name=collection,
                        vectors_config=VectorParams(size=dim, distance=Distance.COSINE),
                    )
                self._client = c
            except Exception:
                self._client = None  # fica in-memory

    def upsert(self, ids: List[str], vectors: List[List[float]], payloads: List[Dict[str, Any]]) -> None:
        if self._client:
            pts = [PointStruct(id=ids[i], vector=vectors[i], payload=payloads[i]) for i in range(len(ids))]
            self._client.upsert(collection_name=self.collection, points=pts)  # type: ignore[call-arg]
        else:
            self._mem.upsert([{"id": ids[i], "vector": vectors[i], "payload": payloads[i]} for i in range(len(ids))])

    def search(self, query: List[float], top_k: int = 5) -> List[Dict[str, Any]]:
        if self._client:
            res = self._client.search(collection_name=self.collection, query_vector=query, limit=top_k)  # type: ignore[call-arg]
            return [{"id": r.id, "payload": r.payload, "score": float(r.score or 0)} for r in res]
        return self._mem.search(query, top_k)
