"""Compatibility shim forwarding to the canonical aurora_platform package."""

from __future__ import annotations

import pkgutil
import sys
from pathlib import Path
from typing import List

__path__ = pkgutil.extend_path(__path__, __name__)  # type: ignore[name-defined]

_repo_root = Path(__file__).resolve().parent.parent
_candidates = [
    _repo_root / "elysian" / "aurora-core" / "src" / "aurora_platform",
    _repo_root / "src" / "aurora_platform",
]

for candidate in _candidates:
    parent = candidate.parent
    if parent.exists() and str(parent) not in sys.path:
        sys.path.insert(0, str(parent))
    if candidate.exists():
        candidate_str = str(candidate)
        if candidate_str not in __path__:
            __path__.append(candidate_str)

__all__: List[str] = []
