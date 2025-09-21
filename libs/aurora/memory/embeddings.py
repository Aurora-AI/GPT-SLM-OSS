# pyright: reportMissingImports=false
from __future__ import annotations

import hashlib
from typing import List, Optional

try:
    import numpy as np  # type: ignore
except Exception:  # numpy opcional para o dummy
    np = None  # type: ignore

try:
    from sentence_transformers import SentenceTransformer  # type: ignore
except Exception:
    SentenceTransformer = None  # type: ignore


class EmbeddingsBackend:
    def __init__(self, model_name: Optional[str] = None) -> None:
        self.model = None
        if SentenceTransformer and model_name:
            try:
                self.model = SentenceTransformer(model_name)
            except Exception:
                self.model = None

    def embed(self, texts: List[str]) -> List[List[float]]:
        if self.model:
            # encode normalizado quando disponível
            return self.model.encode(texts, normalize_embeddings=True).tolist()  # type: ignore[attr-defined]
        # Fallback determinístico e barato (dimensão 8)
        out: List[List[float]] = []
        for t in texts:
            h = hashlib.sha256(t.encode()).hexdigest()
            vec = [int(h[i : i + 8], 16) / 2**32 for i in range(0, 64, 8)]
            out.append(vec)
        return out
