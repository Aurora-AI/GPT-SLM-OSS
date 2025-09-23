from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional
import uuid

from aurora_platform._compat.pydantic import BaseModel, ConfigDict, Field


class PipelineStage(str, Enum):
    LOADER = "loader"
    NORMALIZER = "normalizer"
    CHUNKER = "chunker"
    METADATA = "metadata"
    DEDUPER = "deduper"
    SINK = "sink"


class AssetRef(BaseModel):
    """Represents auxiliary artifacts extracted during loading (images, tables, etc.)."""

    name: str
    sha256: str
    kind: str = "binary"
    content_type: Optional[str] = None
    path: Optional[str] = None


class LoaderRequest(BaseModel):
    source: str
    media_type: str
    content: Optional[str] = None
    tags: Dict[str, Any] = Field(default_factory=dict)


class Asset(BaseModel):
    name: str
    path: str
    sha256: str


class LoaderOutput(BaseModel):
    text: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    assets: List[AssetRef] = Field(default_factory=list)
    raw: Dict[str, Any] = Field(default_factory=dict)


class LoadedDocument(BaseModel):
    schema_version: str
    text_md: str
    assets: List[Asset] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class NormalizedDocument(BaseModel):
    markdown: str
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ChunkRecord(BaseModel):
    id: str
    text: str
    source: str
    order: int
    metadata: Dict[str, Any] = Field(default_factory=dict)


class PipelineDebug(BaseModel):
    stage_timings_ms: Dict[str, float] = Field(default_factory=dict)
    feature_flags: Dict[str, Any] = Field(default_factory=dict)


class IngestionRecord(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    document_id: str = Field(alias="id")
    source: str
    media_type: str
    markdown: str
    metadata: Dict[str, Any] = Field(alias="meta")
    chunks: List[ChunkRecord]
    tags: Dict[str, Any] = Field(default_factory=dict)
    debug: PipelineDebug = Field(default_factory=PipelineDebug)
    schema_version: str = Field(default="v1")
    trace_id: str = Field(default_factory=lambda: str(uuid.uuid4()))


__all__ = [
    "Asset",
    "AssetRef",
    "ChunkRecord",
    "IngestionRecord",
    "LoadedDocument",
    "LoaderOutput",
    "LoaderRequest",
    "NormalizedDocument",
    "PipelineDebug",
    "PipelineStage",
]
