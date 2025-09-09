import os
from functools import lru_cache
from typing import List
import numpy as np

_EMBED_DIM_DEFAULT = int(os.getenv("AURORA_EMBED_DIM", "384"))
_MODEL_NAME = os.getenv("AURORA_EMBED_MODEL",
                        "sentence-transformers/all-MiniLM-L6-v2")


@lru_cache(maxsize=1)
def _load_model():
    try:
        from sentence_transformers import SentenceTransformer
        return SentenceTransformer(_MODEL_NAME)
    except Exception:
        class _Dummy:
            def encode(self, texts, **_):
                rng = np.random.default_rng(42)
                return rng.normal(size=(len(texts), _EMBED_DIM_DEFAULT)).astype("float32")
        return _Dummy()


def embed_texts(texts: List[str]) -> np.ndarray:
    model = _load_model()
    vecs = model.encode(texts, normalize_embeddings=True)
    return np.array(vecs, dtype="float32")
