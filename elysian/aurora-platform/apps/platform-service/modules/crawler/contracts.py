"""Minimal contracts used by crawler tests when canonical contracts aren't
available on disk.

This module intentionally avoids heavy runtime dependencies (pydantic,
etc.) and provides simple dataclass-like fallbacks for tests and shims.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


@dataclass
class Asset:
    name: str
    sha256: str
    mime: Optional[str] = None
    path: Optional[str] = None


@dataclass
class ChunkRecord:
    id: str
    text: str
    source: str
    order: int
    metadata: Dict[str, Any] = field(default_factory=dict)


class PipelineStage(str, Enum):
    LOADER = "loader"
    NORMALIZER = "normalizer"
    CHUNKER = "chunker"
    METADATA = "metadata"
    DEDUPER = "deduper"
    SINK = "sink"


@dataclass
class PipelineDebug:
    stage_timings_ms: Dict[str, float] = field(default_factory=dict)
    feature_flags: Dict[str, Any] = field(default_factory=dict)


@dataclass
class LoaderRequest:
    source: str
    media_type: str
    content: Optional[str] = None
    tags: Dict[str, Any] = field(default_factory=dict)


@dataclass
class IngestionRecord:
    document_id: str
    source: str
    media_type: str
    markdown: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    chunks: List[ChunkRecord] = field(default_factory=list)
    tags: Dict[str, Any] = field(default_factory=dict)
    debug: PipelineDebug = field(default_factory=PipelineDebug)
    schema_version: str = "v1"
    trace_id: str = "fallback"


@dataclass
class LoadedDocument:
    schema_version: str
    text_md: str
    assets: List[Asset] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


__all__ = [
    "Asset",
    "ChunkRecord",
    "IngestionRecord",
    "LoaderRequest",
    "PipelineDebug",
    "PipelineStage",
    "LoadedDocument",
    "ExtractedDocument",
]


@dataclass
class ExtractedDocument:
    schema_version: str
    trace_id: str
    url: str
    title: Optional[str]
    byline: Optional[str]
    language: Optional[str]
    text_md: str
    headings: List[str] = field(default_factory=list)
    links: List[str] = field(default_factory=list)
    assets: List[Asset] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
