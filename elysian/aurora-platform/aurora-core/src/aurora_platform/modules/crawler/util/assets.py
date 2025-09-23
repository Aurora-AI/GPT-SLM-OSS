"""Asset management helpers for the crawler pipeline.

Assets are persisted to a local directory so they can be deduplicated and
referenced deterministically via SHA-256 digests.
"""

from __future__ import annotations

import hashlib
import mimetypes
import os
import pathlib
from typing import Tuple

_ASSETS_DIR = os.environ.get("CRAWLER_ASSETS_DIR", ".crawler_assets")


def sha256_digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def ensure_dir(path: str) -> None:
    pathlib.Path(path).mkdir(parents=True, exist_ok=True)


def guess_ext(mime: str | None, fallback: str = ".bin") -> str:
    if not mime:
        return fallback
    ext = mimetypes.guess_extension(mime)
    # Some mimetypes (e.g. image/jpeg) return .jpe — normalise to .jpg
    if ext == ".jpe":
        return ".jpg"
    return ext or fallback


def save_asset(content: bytes, mime: str | None = None) -> Tuple[str, str]:
    ensure_dir(_ASSETS_DIR)
    digest = sha256_digest(content)
    ext = guess_ext(mime)
    name = f"{digest}{ext}"
    path = os.path.join(_ASSETS_DIR, name)
    if not os.path.exists(path):
        with open(path, "wb") as handle:
            handle.write(content)
    return name, path


__all__ = ["save_asset", "sha256_digest", "guess_ext", "ensure_dir"]
