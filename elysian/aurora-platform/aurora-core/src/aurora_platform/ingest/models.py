from __future__ import annotations

from typing import Any, Dict, Optional

from aurora_platform._compat.pydantic import BaseModel, Field


class IngestRequest(BaseModel):
    source_url: Optional[str] = Field(default=None)
    file_b64: Optional[str] = Field(default=None)
    mime: Optional[str] = Field(default=None)


class Chunk(BaseModel):
    id: str
    doc_id: str
    order: int
    text: str
    section: Optional[str] = Field(default=None)
    page: Optional[int] = Field(default=None)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class IngestResult(BaseModel):
    doc_id: str
    chunks_count: int
