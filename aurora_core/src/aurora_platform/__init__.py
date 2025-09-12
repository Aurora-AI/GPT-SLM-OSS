"""
Compatibility shim: expose the canonical 'aurora_platform' package under
the legacy import path 'aurora_core.src.aurora_platform' or 'aurora_core.src'.

This file makes 'from aurora_core.src.aurora_platform import X' resolve to
the actual package located in 'aurora-core/src/aurora_platform'.
"""
import importlib
import sys
import os

# Determine canonical package path
_repo_root = os.path.abspath(os.path.join(
    os.path.dirname(__file__), '..', '..', '..'))
_canonical_src = os.path.join(_repo_root, 'aurora-core', 'src')
if os.path.isdir(_canonical_src) and _canonical_src not in sys.path:
    sys.path.insert(0, _canonical_src)

# Re-export the canonical aurora_platform package
_canonical = importlib.import_module('aurora_platform')
for _name, _obj in vars(_canonical).items():
    if _name.startswith('__'):
        continue
    globals()[_name] = _obj
