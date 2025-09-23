"""Compatibility shim for imports like ``aurora_platform.src.router``.

This file lives at ``src/aurora_platform/src/__init__.py`` so that when the
repository is checked out (and the project root is on sys.path) imports such as
``aurora_platform.src.router.router_service`` resolve to the implementation
located under the legacy folder ``aurora-platform/src/`` (or alternatives).

This is a minimal, defensive shim intended to remain until the codebase is
fully normalized to a single layout.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from typing import Any

# Compute repository root from this file's location. Path structure is expected:
#   <repo>/src/aurora_platform/src/__init__.py
# parents: [0]=.../src, [1]=.../aurora_platform, [2]=.../src, [3]=<repo>
_here = Path(__file__).resolve()
try:
    _repo_root = _here.parents[3]
except IndexError:
    _repo_root = _here.parents[len(_here.parents) - 1]

# Ensure repo root is on sys.path so imports that rely on it can succeed.
if str(_repo_root) not in sys.path:
    sys.path.insert(0, str(_repo_root))

# Candidate implementation locations to expose as `aurora_platform.src`.
_candidates = [
    _repo_root / "aurora-platform" / "src",
    _repo_root / "aurora_platform" / "src",
    _repo_root / "src",
]

# Add existing candidate paths to this package's __path__ so subpackages are
# resolved from the implementation location.
for _p in _candidates:
    if _p.exists() and str(_p) not in __path__:  # type: ignore[name-defined]
        __path__.insert(0, str(_p))  # type: ignore[name-defined]

# done - keep __all__ minimal
__all__ = []


# Garante compatibilidade extra: tenta localizar e expor o pacote router que vive
# fora da árvore padrão do pacote, por exemplo em
# elysian/aurora-platform/src/router/router_service.py
try:
    import sys
    from pathlib import Path

    _here = Path(__file__).resolve()
    # Procura por um candidato razoável subindo alguns níveis
    for i in range(1, 8):
        if i < len(_here.parents):
            root = _here.parents[i]
        else:
            root = None
        if not root:
            break
        candidate = root / "elysian" / "aurora-platform" / "src"
        if candidate.is_dir():
            p = str(candidate)
            if p not in sys.path:
                sys.path.insert(0, p)
            break
except Exception:
    # Não falha a importação do pacote se não encontrar o path legado.
    pass
