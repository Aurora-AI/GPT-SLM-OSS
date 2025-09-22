# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import Any


@dataclass
class DocxResult:
    content_markdown: str
    source: str
    metadata: dict[str, Any]

    @property
    def sha256(self) -> str:
        import hashlib as _h

        h = _h.sha256()
        h.update(self.content_markdown.encode("utf-8", errors="ignore"))
        return h.hexdigest()


class DocxLoader:
    """
    Loader específico para DOCX -> Markdown usando 'markitdown'.
    """

    def __init__(self, extra_meta: dict[str, Any] | None = None) -> None:
        # lazy import to allow environments without markitdown to still import this module
        try:
            from markitdown import MarkItDown  # type: ignore

            self.mid = MarkItDown()
        except Exception:  # pragma: no cover
            self.mid = None
        self.extra_meta = extra_meta or {}

    def load(self, docx_path: str, source: str | None = None) -> list[DocxResult]:
        """Load a DOCX file and return a list with a single DocxResult.

        Accepts an optional `source` keyword to keep compatibility with other
        loader implementations that pass the original URL/path as `source`.
        """
        if not os.path.exists(docx_path):
            raise FileNotFoundError(
                f"Arquivo DOCX não encontrado: {docx_path}")

        # MarkItDown já retorna markdown consolidado
        md = ""
        if self.mid is not None:
            out = self.mid.convert(docx_path)
            md = getattr(out, "text_content", "") or ""

        # Fallback: se a conversão não capturou headings (ex.: 'Relatório Aurora')
        # usar python-docx para extrair parágrafos e preservar estilos de heading.
        try:
            if "Heading" not in md:
                import docx as _docx  # type: ignore

                d = _docx.Document(docx_path)
                parts = []
                for p in d.paragraphs:
                    txt = (p.text or "").strip()
                    if not txt:
                        continue
                    style_name = getattr(
                        getattr(p, "style", None), "name", "") or ""
                    if style_name and style_name.lower().startswith("heading"):
                        m = re.search(r"(\d+)", style_name)
                        level = int(m.group(1)) if m else 1
                        parts.append(("#" * max(1, level)) + " " + txt)
                    else:
                        parts.append(txt)
                if parts:
                    md = "\n\n".join(parts)
        except ImportError:
            # python-docx não está instalado, não podemos usar o fallback.
            pass
        except Exception:  # pragma: no cover
            # keep original md if python-docx not available or parsing fails
            pass

        meta = {
            "loader": "markitdown",
            "mime_type": "text/markdown",
            **self.extra_meta,
        }
        resolved_source = source or os.path.abspath(docx_path)
        return [DocxResult(content_markdown=md, source=resolved_source, metadata=meta)]
