"""MIME sniffing helpers."""

from __future__ import annotations

import mimetypes
from typing import Optional

try:  # pragma: no cover - import guard for optional dependency
    import magic  # type: ignore[attr-defined]
except Exception:  # pragma: no cover
    magic = None  # type: ignore[assignment]


def sniff_bytes(payload: bytes) -> str:
    if magic is not None:
        try:
            return magic.from_buffer(payload, mime=True)  # type: ignore[call-arg]
        except Exception:
            pass
    return "application/octet-stream"


def sniff_path(path: str, *, read_limit: int = 4096) -> str:
    try:
        with open(path, "rb") as handle:
            chunk = handle.read(read_limit)
        sniffed = sniff_bytes(chunk)
        if sniffed != "application/octet-stream":
            return sniffed
    except Exception:
        pass
    guess, _ = mimetypes.guess_type(path)
    return guess or "application/octet-stream"
