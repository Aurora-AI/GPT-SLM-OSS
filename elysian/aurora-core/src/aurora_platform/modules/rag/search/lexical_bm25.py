from __future__ import annotations
from typing import Iterable, List
from typing import Any, List, Sequence

try:
    from rank_bm25 import BM25Okapi
except Exception as e:
    raise ImportError("rank-bm25 não instalado. pip install rank-bm25") from e


class LexicalBM25:
    """
    Shim leve que expõe a API típica esperada nos testes:
      - __init__(corpus_tokens: Sequence[Sequence[str]])
      - get_scores(query_tokens: Sequence[str]) -> List[float]
      - get_top_n(query_tokens: Sequence[str], documents: Sequence[Any], n: int) -> List[Any]
    """

    def __init__(self, corpus_tokens: Sequence[Sequence[str]]):
        self._bm25 = BM25Okapi(corpus_tokens)

    def get_scores(self, query_tokens: Sequence[str]) -> List[float]:
        return list(self._bm25.get_scores(query_tokens))

    def get_top_n(self, query_tokens: Sequence[str], documents: Sequence[Any], n: int) -> List[Any]:
        return self._bm25.get_top_n(query_tokens, documents, n)


try:
    from rank_bm25 import BM25Okapi
except Exception:  # pragma: no cover - optional dependency
    BM25Okapi = None  # type: ignore


class LexicalBM25:
    """Tiny compatibility wrapper around rank_bm25.BM25Okapi.

    The real project sometimes provides its own implementation; tests expect
    a class named LexicalBM25 with a simple constructor that accepts an
    iterable of tokenized documents and exposes get_top_n/ get_scores helpers.
    This shim adapts the rank_bm25 API.
    """

    def __init__(self, corpus: Iterable[Iterable[str]]):
        if BM25Okapi is None:
            raise RuntimeError("rank_bm25 is not installed")
        # store corpus as list[list[str]]
        self._corpus = [list(doc) for doc in corpus]
        self._bm25 = BM25Okapi(self._corpus)

    def get_scores(self, query_tokens: Iterable[str]) -> List[float]:
        return list(self._bm25.get_scores(list(query_tokens)))

    def get_top_n(self, query_tokens: Iterable[str], documents: List[str], n: int = 5) -> List[str]:
        # documents is expected to be a list of original document texts that
        # align with the corpus order
        scores = list(self._bm25.get_scores(list(query_tokens)))
        idx = sorted(range(len(scores)),
                     key=lambda i: scores[i], reverse=True)[:n]
        return [documents[i] for i in idx]
