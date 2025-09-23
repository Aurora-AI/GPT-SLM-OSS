from __future__ import annotations

from .docx_loader import load_docx
from .loaders import DoclingLoader, load_pdf, load_xlsx

__all__ = ["DoclingLoader", "load_pdf", "load_xlsx", "load_docx"]
