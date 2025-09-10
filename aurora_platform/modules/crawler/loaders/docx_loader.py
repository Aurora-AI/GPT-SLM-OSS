from __future__ import annotations

from typing import Dict

# Minimal DocxLoader stub used during test collection/run.
# Real implementation would parse .docx files; here we return an empty text payload.

LoadedDocument = Dict[str, object]


class DocxLoader:
    def load(self, *, source: str, content_type: str | None = None) -> LoadedDocument:
        return {
            "text": "",
            "metadata": {
                "source": source,
                "content_type": content_type
                or "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                "engine": "noop-stub",
            },
        }
