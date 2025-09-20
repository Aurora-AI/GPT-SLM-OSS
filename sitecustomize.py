"""
sitecustomize.py — early sys.path adjustments for test discovery

This file is intentionally minimal and designed to be loaded by the
Python interpreter automatically on startup (when available on sys.path).
It ensures the consolidated source tree ('elysian/aurora-core/src') and the
top-level 'scripts' directory are present on sys.path before pytest
begins test collection, avoiding subtle import-order issues.

Remove this file once the repository's packaging/CI installs the package
in editable mode (pip install -e aurora-core) or when import paths are
fully normalized.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

# Determine repository root (assume this file is at repo root)
ROOT = Path(__file__).resolve().parent

# Paths to ensure are on sys.path (insert at front to take precedence)
PATHS = [
    str(ROOT.resolve()),
    str((ROOT / "src").resolve()),
    str((ROOT / "elysian" / "aurora-core" / "src").resolve()),
    str((ROOT / "elysian" / "aurora-platform" / "src").resolve()),
    str((ROOT / "scripts").resolve()),
]

for p in PATHS:
    if p and p not in sys.path and Path(p).exists():
        sys.path.insert(0, p)

# Ensure tests see a deterministic TESTING environment variable
os.environ.setdefault("TESTING", "1")

# Use a repo-local temporary directory to avoid cross-device rename/link errors
# Many tests create a temp file and then rename into the source tree. If the
# system temp directory is on a different device, os.replace/os.rename fails
# with errno 18. Use a .tmp directory inside the repo for test runs.
REPO_TMP = ROOT / ".tmp"
REPO_TMP.mkdir(exist_ok=True)
tempfile.tempdir = str(REPO_TMP)
os.environ.setdefault("TMPDIR", str(REPO_TMP))
