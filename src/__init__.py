"""Compatibility package 'src' that maps to legacy 'aurora-platform/src'.

Some legacy modules use imports like 'from src.hrm.hrm_loader import ...'.
This shim sets the package __path__ to point at the legacy sources so those
imports resolve during the transition.
"""

from pathlib import Path

_repo_root = Path(__file__).resolve().parents[1]
_legacy = _repo_root / "elysian" / "aurora-platform" / "src"
if _legacy.exists():
    __path__ = [str(_legacy)]
