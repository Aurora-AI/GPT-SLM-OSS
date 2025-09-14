"""Compatibility shim: re-export the original aurora-platform hrm.engine.

This shim deterministically loads the original implementation from the
repository path 'aurora-platform/src/hrm/engine.py' and re-exports public
symbols. We avoid importing the package by name to prevent recursion when
the consolidated package is earlier on sys.path during test collection.
"""

import importlib.util
from pathlib import Path


def _load_orig_by_path() -> object:
    repo_root = Path(__file__).resolve().parents[5]
    candidate = repo_root / "aurora-platform" / "src" / "hrm" / "engine.py"
    if not candidate.exists():
        raise ImportError(
            f"Original aurora-platform hrm.engine not found at: {candidate}")
    spec = importlib.util.spec_from_file_location(
        "_orig_hrm_engine", str(candidate))
    if spec is None:
        raise ImportError(
            f"Não foi possível encontrar o spec do módulo para {candidate}")
    mod = importlib.util.module_from_spec(spec)
    loader = getattr(spec, "loader", None)
    if loader is None:
        raise ImportError(
            f"Spec para {candidate} não possui loader disponível")
    loader.exec_module(mod)  # type: ignore
    return mod


_orig = _load_orig_by_path()

for _name in dir(_orig):
    if not _name.startswith("__"):
        globals()[_name] = getattr(_orig, _name)
