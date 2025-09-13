"""
sitecustomize.py — early sys.path adjustments for test discovery

This file is intentionally minimal and designed to be loaded by the
Python interpreter automatically on startup (when available on sys.path).
It ensures the consolidated source tree ('aurora-core/src') and the
top-level 'scripts' directory are present on sys.path before pytest
begins test collection, avoiding subtle import-order issues.

Remove this file once the repository's packaging/CI installs the package
in editable mode (pip install -e aurora-core) or when import paths are
fully normalized.
"""
from __future__ import annotations

import sys
from pathlib import Path

# Determine repository root (assume this file is at repo root)
ROOT = Path(__file__).resolve().parent

# Paths to ensure are on sys.path (insert at front to take precedence)
PATHS = [
    str((ROOT / "aurora-core" / "src").resolve()),
    str((ROOT / "scripts").resolve()),
]

for p in PATHS:
    if p and p not in sys.path and Path(p).exists():
        sys.path.insert(0, p)
