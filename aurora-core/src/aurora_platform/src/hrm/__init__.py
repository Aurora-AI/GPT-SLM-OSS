"""Compatibility shim mapping aurora_platform.src.hrm -> existing hrm sources.

This module inserts the original 'aurora-platform/src' on sys.path and imports
the 'hrm' package from there, exposing it as 'aurora_platform.src.hrm'.
"""
from pathlib import Path
import sys
import importlib

_repo_root = Path.cwd()
_alt_src = _repo_root / 'aurora-platform' / 'src'
if _alt_src.exists() and str(_alt_src) not in sys.path:
    sys.path.insert(0, str(_alt_src))

try:
    _hrm = importlib.import_module('hrm')
    # Make it available as aurora_platform.src.hrm
    import sys as _sys
    _sys.modules.setdefault('aurora_platform.src.hrm', _hrm)
    # Re-export names for convenience
    for _n, _o in vars(_hrm).items():
        if not _n.startswith('__'):
            globals()[_n] = _o
except Exception:
    # If import fails, leave module empty; imports will raise downstream
    pass
