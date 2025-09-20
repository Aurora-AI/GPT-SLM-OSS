"""Security guards for crawler ingestion inputs."""

from __future__ import annotations

import os
from typing import Iterable, Optional

try:  # pragma: no cover - dependency optional in certain environments
    import magic  # type: ignore
except Exception:  # pragma: no cover
    magic = None  # type: ignore

MAX_MB = int(os.getenv("CRAWLER_MAX_FILE_MB", "50"))


def _detect_mime(blob: bytes) -> Optional[str]:
    if magic is None:
        return None
    try:
        return magic.from_buffer(blob, mime=True)  # type: ignore[arg-type]
    except Exception:
        return None


def assert_safe_blob(blob: bytes, allowed_mimes: Iterable[str] | None = None) -> Optional[str]:
    if len(blob) > MAX_MB * 1024 * 1024:
        raise ValueError("E_TOO_LARGE")
    detected = _detect_mime(blob)
    if allowed_mimes:
        allowed = {mime.lower() for mime in allowed_mimes}
        if detected and detected.lower() not in allowed:
            # DOCX files are typically zip containers; allow generic zip if configured
            if not (detected.lower() == "application/zip" and "application/zip" in allowed):
                raise ValueError(f"E_BAD_MIME:{detected}")
    return detected


__all__ = ["assert_safe_blob"]
