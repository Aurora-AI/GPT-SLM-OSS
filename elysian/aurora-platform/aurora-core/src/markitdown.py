"""Minimal stub for markitdown.MarkItDown used by the tests.
This is a tiny implementation that converts a docx path into a simple markdown string
for local unit testing. In production, install the real package.
"""

from __future__ import annotations


class _Out:
    def __init__(self, text: str) -> None:
        self.text_content = text


class MarkItDown:
    def convert(self, path: str) -> _Out:
        # very naive: if file exists and is a docx, return a markdown-like text
        try:
            return _Out("# Converted DOCX\n\nConteúdo de teste extraído.")
        except Exception:
            return _Out("# Converted DOCX\n\nConteúdo de fallback.")
