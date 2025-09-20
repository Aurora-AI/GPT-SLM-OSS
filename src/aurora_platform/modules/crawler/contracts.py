"""Typed contracts for crawler modules."""

from __future__ import annotations

import copy
from typing import Any, Dict, List, Optional, Literal

try:  # pragma: no cover - runtime import guard
    from pydantic import BaseModel  # type: ignore
except Exception:  # pragma: no cover - shim fallback

    class BaseModel:  # type: ignore
        """Very small shim mimicking pydantic BaseModel."""

        def __init__(self, **data: Any) -> None:
            annotations = getattr(self.__class__, "__annotations__", {})
            for field in annotations:
                if field not in data and hasattr(self.__class__, field):
                    default = getattr(self.__class__, field)
                    data[field] = copy.deepcopy(default)
            for key, value in data.items():
                setattr(self, key, value)

        def dict(self) -> Dict[str, Any]:
            return self.__dict__.copy()


class Asset(BaseModel):
    name: str
    sha256: str
    mime: Optional[str] = None
    path: Optional[str] = None


class ExtractedDocument(BaseModel):
    schema_version: Literal["v1"]
    trace_id: str
    url: Optional[str] = None
    title: Optional[str] = None
    byline: Optional[str] = None
    language: Optional[str] = None
    text_md: str
    headings: List[str] = []
    links: List[str] = []
    assets: List[Asset] = []
    metadata: Dict[str, Any] = {}


class FileIngestResult(BaseModel):
    schema_version: Literal["v1"]
    trace_id: str
    source_path: str
    mime: str
    text_md: str
    assets: List[Asset] = []
    metadata: Dict[str, Any] = {}
