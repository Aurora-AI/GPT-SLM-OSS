"""Helpers for basic Markdown formatting."""

from __future__ import annotations

from typing import Iterable

_PUNCTUATION = (".", ",", "!", "?", ";", ":")


def _normalize_inline(text: str) -> str:
    for punct in _PUNCTUATION:
        text = text.replace(f" {punct}", punct)
    return text


def h(level: int, text: str) -> str:
    level = max(1, min(level, 6))
    text = _normalize_inline(text.strip()) if text else ""
    return f"{'#' * level} {text}" if text else ""


def para(text: str) -> str:
    return _normalize_inline(text.strip())


def join_blocks(blocks: Iterable[str]) -> str:
    return "\n\n".join(block for block in blocks if block and block.strip())
