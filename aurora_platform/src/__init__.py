"""Compatibility package to map 'aurora_platform.src' to legacy sources.

This package sets its __path__ to include the legacy 'aurora-platform/src'
directory (if present) so imports like 'aurora_platform.src.hrm.engine'
resolve to the original modules during the transition.
"""
from pathlib import Path
import sys

_repo_root = Path(__file__).resolve().parents[2]
_legacy = _repo_root / 'aurora-platform' / 'src'
if _legacy.exists():
    # Set __path__ so import machinery looks into the legacy sources
    __path__ = [str(_legacy)]
else:
    __path__ = __path__  # fallback to normal package behavior
