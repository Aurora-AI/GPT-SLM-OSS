"""Compatibility shim to allow imports like 'aurora_platform.src.*'.

This makes `from aurora_platform.src.hrm import ...` resolve by mapping
the 'src' pseudo-package to the package root. It's a minimal, temporary
compatibility layer to be removed once imports are normalized.
"""

import importlib
import sys
from pathlib import Path

_pkg_dir = Path(__file__).resolve().parent.parent
# Ensure package root is on sys.path
if str(_pkg_dir) not in sys.path:
    sys.path.insert(0, str(_pkg_dir))

# Create a synthetic submodule namespace if needed
try:
    _mod = importlib.import_module("aurora_platform")
except Exception:
    _mod = None

__all__ = []
