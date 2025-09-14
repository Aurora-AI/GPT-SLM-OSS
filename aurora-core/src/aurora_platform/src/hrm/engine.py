"""Compatibility shim: re-export the original aurora-platform hrm.engine.

This shim deterministically loads the original implementation from the
repository path 'aurora-platform/src/hrm/engine.py' and re-exports public
symbols. We avoid importing the package by name to prevent recursion when
the consolidated package is earlier on sys.path during test collection.
"""

import importlib.util
import sys
from pathlib import Path


def _load_orig_by_path() -> object:
    repo_root = Path(__file__).resolve().parents[5]
    candidate = repo_root / "aurora-platform" / "src" / "hrm" / "engine.py"
    if not candidate.exists():
        raise ImportError(
            f"Original aurora-platform hrm.engine not found at: {candidate}")
    # The legacy package expects to use relative imports like
    # `from .hrm_loader import ...`. To support that when we load the
    # implementation directly from a file, preload the sibling module
    # under the package name expected by the legacy code, then load the
    # engine module with a package-qualified name so relative imports
    # resolve correctly.
    package_base = "aurora_platform.src.hrm"

    # Preload hrm_loader
    loader_path = candidate.parent / "hrm_loader.py"
    if not loader_path.exists():
        raise ImportError(f"Expected hrm_loader not found at: {loader_path}")

    loader_spec = importlib.util.spec_from_file_location(
        f"{package_base}.hrm_loader", str(loader_path)
    )
    if loader_spec is None or loader_spec.loader is None:
        raise ImportError(
            f"Não foi possível obter spec/loader para {loader_path}")
    loader_mod = importlib.util.module_from_spec(loader_spec)
    sys.modules[loader_spec.name] = loader_mod
    loader_spec.loader.exec_module(loader_mod)  # type: ignore

    # Now load the engine module under the same package namespace
    engine_spec = importlib.util.spec_from_file_location(
        f"{package_base}.engine", str(candidate)
    )
    if engine_spec is None or engine_spec.loader is None:
        raise ImportError(
            f"Não foi possível obter spec/loader para {candidate}")
    engine_mod = importlib.util.module_from_spec(engine_spec)
    sys.modules[engine_spec.name] = engine_mod
    engine_spec.loader.exec_module(engine_mod)  # type: ignore
    return engine_mod


_orig = _load_orig_by_path()

for _name in dir(_orig):
    if not _name.startswith("__"):
        globals()[_name] = getattr(_orig, _name)
