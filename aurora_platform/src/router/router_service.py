"""Top-level package shim that re-exports the legacy router implementation.

Placing this file under `aurora_platform/src/router/router_service.py` ensures
that Python's import system can find the module regardless of package search
path ordering during pytest collection. It delegates to the legacy
`router.router_service` implementation.
"""
from importlib import import_module

try:
    _real = import_module("router.router_service")
except Exception:
    # Re-raise so tests see the original import error (e.g., missing deps)
    raise

# Re-export expected attributes
from router.router_service import (  # noqa: F401
    _allowed_module,
    _dispatch_internal_python,
    load_registry,
)

__all__ = ["_allowed_module", "_dispatch_internal_python", "load_registry"]
