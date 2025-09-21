from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class IngestedDocument(BaseModel):
    doc_id: str
    title: Optional[str] = None
    text: str
    url: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class AskRequest(BaseModel):
    query: str
    k: int = 5
    score_threshold: float = 0.12
    # filtros de igualdade simples: {"source":"smoke", "year":2024}
    filters: Dict[str, Any] = Field(default_factory=dict)


class RetrievedChunk(BaseModel):
    doc_id: str
    chunk_id: str
    text: str
    score: float
    title: Optional[str] = None
    url: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    # novos (opcionais)
    score_vector: Optional[float] = None
    score_rerank: Optional[float] = None
    highlights: List[Dict[str, Any]] = Field(default_factory=list)


class AskResponse(BaseModel):
    query: str
    results: List[RetrievedChunk]
