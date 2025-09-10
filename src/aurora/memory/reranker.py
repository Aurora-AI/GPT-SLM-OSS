# pyright: reportMissingImports=false
from __future__ import annotations

import re
from typing import List, Optional

try:
    # CrossEncoder está no sentence-transformers
    from sentence_transformers import CrossEncoder  # type: ignore
except Exception:
    CrossEncoder = None  # type: ignore


def _tokenize(text: str) -> List[str]:
    return [t.lower() for t in re.findall(r"\w+", text)]


class RerankerBackend:
    """
    .score(query, passages) -> List[float]
    - Se CrossEncoder estiver disponível, usa um modelo padrão compatível.
    - Fallback: escore léxico (proporção de termos do query presentes no passage).
    """

    def __init__(self, model_name: Optional[str] = None) -> None:
        self.model = None
        if CrossEncoder and model_name:
            try:
                self.model = CrossEncoder(model_name)
            except Exception:
                self.model = None
        elif CrossEncoder:
            try:
                # modelo leve e comum
                self.model = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
            except Exception:
                self.model = None

    def score(self, query: str, passages: List[str]) -> List[float]:
        if self.model:
            pairs = [[query, p] for p in passages]
            try:
                scores = self.model.predict(pairs)  # type: ignore[attr-defined]
                return [float(s) for s in scores]
            except Exception:
                pass
        # Fallback léxico simples
        q_tokens = set(_tokenize(query))
        out: List[float] = []
        for p in passages:
            p_tokens = set(_tokenize(p))
            inter = len(q_tokens & p_tokens)
            denom = len(q_tokens) or 1
            out.append(inter / denom)
        return out
