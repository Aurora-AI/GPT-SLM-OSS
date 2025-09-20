"""Thin shim that exposes the canonical ingestion helpers from aurora-core."""

from __future__ import annotations

from importlib import import_module

_docling = import_module("aurora_platform.ingest.docling_pipeline")

DocQuality = getattr(_docling, "DocQuality")
assess_quality = getattr(_docling, "assess_quality")
parse_pdf = getattr(_docling, "parse_pdf")
parse_docx = getattr(_docling, "parse_docx")
parse_xlsx = getattr(_docling, "parse_xlsx")

__all__ = ["DocQuality", "assess_quality", "parse_pdf", "parse_docx", "parse_xlsx"]
