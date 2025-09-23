"""
Shim de compatibilidade: permite imports como 'aurora_platform.src.hrm.*'
redirecionando para o código real em 'aurora-platform/src/hrm'.
"""

import importlib
import sys
import types
from pathlib import Path

# Caminho real do código hrm consolidado
_core_root = Path(__file__).resolve().parent.parent.parent.parent.parent
_real_hrm = _core_root.parent / "aurora-platform" / "src" / "hrm"
if str(_real_hrm) not in sys.path:
    sys.path.insert(0, str(_real_hrm))

# Reexporta submódulos reais se existirem
for mod in ("engine", "hrm_loader"):
    try:
        imported = importlib.import_module(mod)
        globals()[mod] = imported
    except Exception:
        pass
"""Compatibility shim mapping aurora_platform.src.hrm -> existing hrm sources.

This module inserts the original 'aurora-platform/src' on sys.path and imports
the 'hrm' package from there, exposing it as 'aurora_platform.src.hrm'.
"""

# Locate the original hrm sources (from the legacy aurora-platform layout)
_repo_root = _core_root.parent
_hrm_dir = _repo_root / "aurora-platform" / "src" / "hrm"

if _hrm_dir.exists():
    mod_name = "aurora_platform.src.hrm"
    # Create a module object that acts as the package and set its __path__ to the real hrm dir
    mod = types.ModuleType(mod_name)
    mod.__path__ = [str(_hrm_dir)]
    # Register in sys.modules so import machinery can load submodules under this package name
    sys.modules.setdefault(mod_name, mod)
else:
    # leave empty package; imports will fail downstream with ModuleNotFoundError
    pass
