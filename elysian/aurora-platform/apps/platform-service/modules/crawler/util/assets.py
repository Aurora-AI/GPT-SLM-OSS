"""Compatibility shim: expose assets helpers from canonical aurora-core tree.

When pytest/import machinery resolves the repo-local `src/` util package first
we still want tests to be able to import `aurora_platform.modules.crawler.util.assets`.
This shim forwards to the canonical implementation when available.
"""

from __future__ import annotations

import importlib
import os
from typing import Tuple

try:  # prefer canonical implementation
    mod = importlib.import_module(
        "aurora_platform.modules.crawler.util.assets")
    save_asset = getattr(mod, "save_asset")
    sha256_digest = getattr(mod, "sha256_digest")
    guess_ext = getattr(mod, "guess_ext")
    ensure_dir = getattr(mod, "ensure_dir")
except Exception:
    # Minimal fallback implementations (rare in tests)
    import hashlib
    import mimetypes

    _ASSETS_DIR = os.environ.get("CRAWLER_ASSETS_DIR", ".crawler_assets")

    def sha256_digest(payload: bytes) -> str:
        return hashlib.sha256(payload).hexdigest()

    def ensure_dir(path: str) -> None:
        os.makedirs(path, exist_ok=True)

    def guess_ext(mime: str | None, fallback: str = ".bin") -> str:
        if not mime:
            return fallback
        ext = mimetypes.guess_extension(mime)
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
