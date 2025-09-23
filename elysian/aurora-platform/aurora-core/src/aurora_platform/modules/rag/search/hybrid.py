from __future__ import annotations
from typing import Dict, Iterable, List
from dataclasses import dataclass

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence


@dataclass(frozen=False)
class Hit:
    id: str
    score: float
    payload: Optional[dict] = field(default=None)
    source: Optional[str] = field(default=None)


def rrf_fuse(result_lists: Sequence[Sequence[Hit]], k: float = 60.0, topk: Optional[int] = None) -> List[Hit]:
    """
    Reciprocal Rank Fusion (RRF):
      score(id) = sum(1 / (k + rank_i)) for each list i where rank starts at 1.
    """
    ranks: Dict[str, float] = {}
    meta: Dict[str, Hit] = {}

    for lst in result_lists:
        for r, h in enumerate(lst, start=1):
            ranks[h.id] = ranks.get(h.id, 0.0) + 1.0 / (k + r)
            if h.id not in meta:
                meta[h.id] = Hit(id=h.id, score=0.0,
                                 payload=h.payload, source=h.source)

    fused = [Hit(id=i, score=s, payload=meta[i].payload,
                 source=meta[i].source) for i, s in ranks.items()]
    fused.sort(key=lambda x: x.score, reverse=True)
    return fused[:topk] if topk else fused


@dataclass
class Hit:
    id: str
    score: float
    payload: Dict
    source: str


def rrf_fuse(vector_hits: Iterable[Hit], lexical_hits: Iterable[Hit], top_k: int = 10, k: float = 60.0) -> List[Hit]:
    """Simple Reciprocal Rank Fusion (RRf) implementation.

    This function takes two iterables of Hit objects (vector and lexical/BM25)
    and returns the fused top_k hits ordered by fused score.
    """
    scores: Dict[str, float] = {}
    ranks: Dict[str, int] = {}

    def process(hs, weight=1.0):
        for idx, h in enumerate(hs, start=1):
            ranks.setdefault(h.id, 0)
            # reciprocal rank contribution
            scores[h.id] = scores.get(h.id, 0.0) + 1.0 / (k + idx)

    process(vector_hits)
    process(lexical_hits)

    # collect hits by id (prefer vector payload if present)
    id_to_hit: Dict[str, Hit] = {}
    for h in list(vector_hits) + list(lexical_hits):
        if h.id not in id_to_hit:
            id_to_hit[h.id] = h

    ordered = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[
        :top_k]
    return [id_to_hit[i] for i, _ in ordered]
