"""Compatibility shim mapping aurora_platform.src.hrm -> existing hrm sources.

This module inserts the original 'aurora-platform/src' on sys.path and imports
the 'hrm' package from there, exposing it as 'aurora_platform.src.hrm'.
"""
from pathlib import Path
import sys
import types

# Locate the original hrm sources (from the legacy aurora-platform layout)
_repo_root = Path.cwd()
_hrm_dir = _repo_root / 'aurora-platform' / 'src' / 'hrm'

if _hrm_dir.exists():
    mod_name = 'aurora_platform.src.hrm'
    # Create a module object that acts as the package and set its __path__ to the real hrm dir
    mod = types.ModuleType(mod_name)
    mod.__path__ = [str(_hrm_dir)]
    # Register in sys.modules so import machinery can load submodules under this package name
    sys.modules.setdefault(mod_name, mod)
else:
    # leave empty package; imports will fail downstream with ModuleNotFoundError
    pass
