
"""Shim package to redirect legacy imports from `aurora_core.src` to
the canonical `aurora_platform` package under `aurora-core/src`.

This module tries to import the canonical package and exposes it as a
top-level attribute so code importing `aurora_core.src.aurora_platform`
continues to work during the transition.
"""
import importlib
import sys
from types import ModuleType

try:
    _aurora_platform = importlib.import_module("aurora_platform")
except Exception:
    _aurora_platform = None

__all__ = ["aurora_platform"]

# Re-export for attribute-style imports
aurora_platform = _aurora_platform

# Also insert a module alias so import machinery can locate
# `aurora_core.src.aurora_platform` as a proper module/package and
# delegate to the canonical `aurora_platform` package. This is required
# because attribute re-exports in a parent package are not sufficient for
# importlib to find submodules during dotted imports.
if _aurora_platform is not None:
    alias_name = "aurora_core.src.aurora_platform"
    if alias_name not in sys.modules:
        # Use the canonical module object as the alias. This makes
        # `import aurora_core.src.aurora_platform.services` succeed.
        sys.modules[alias_name] = _aurora_platform
    # Also ensure a top-level 'aurora_core.src' package entry exists so
    # importlib's package checks succeed. Create a minimal ModuleType if
    # necessary.
    src_pkg_name = "aurora_core.src"
    if src_pkg_name not in sys.modules:
        src_mod = ModuleType(src_pkg_name)
        # set __path__ so importlib treats it as a package
        src_mod.__path__ = []
        sys.modules[src_pkg_name] = src_mod
    # Create aliases for commonly accessed subpackages so dotted imports
    # like 'aurora_core.src.aurora_platform.services.X' resolve to the
    # canonical package's modules.
    for sub in ("services", "modules", "core", "clients", "api"):
        try:
            submod = importlib.import_module(f"aurora_platform.{sub}")
        except Exception:
            submod = None
        if submod is not None:
            alias_sub = f"aurora_core.src.aurora_platform.{sub}"
            if alias_sub not in sys.modules:
                sys.modules[alias_sub] = submod
