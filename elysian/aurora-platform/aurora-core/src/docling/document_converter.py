"""Minimal fallback stub for docling.document_converter.DocumentConverter
This stub is used only to enable local testing when real 'docling' package
is not installed. It provides a convert(path) method returning an object
with a `.document.export_to_markdown()` method.
"""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass
class _Document:
    text: str

    def export_to_markdown(self) -> str:
        # very small conversion: return the raw text as-is
        return self.text


@dataclass
class _Result:
    document: _Document


class DocumentConverter:
    def __init__(self) -> None:
        pass

    def convert(self, path: str) -> _Result:
        # If it's an HTML or txt file, extract text naively; for docx/pdf return placeholder
        _, ext = os.path.splitext(path.lower())
        text = f"[stub conversion for {path}]"
        try:
            if ext in (".html", ".htm", ".txt"):
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    text = f.read()
        except Exception:
            pass
        return _Result(document=_Document(text=text))
