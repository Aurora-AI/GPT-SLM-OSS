"""Proxy module to re-export symbols from the legacy `router.router_service`.

This allows imports like `from aurora_platform.src.router.router_service import ...`
to resolve via the repo-local path, while delegating implementation to the
legacy `elysian/aurora-platform/src/router/router_service.py`.
"""
from importlib import import_module

try:
    _real = import_module("router.router_service")
except Exception:
    # Re-raise to make failures visible during test runs
    raise

# Re-export the symbols the tests expect
from router.router_service import (  # noqa: F401
    _allowed_module,
    _dispatch_internal_python,
    load_registry,
)

__all__ = ["_allowed_module", "_dispatch_internal_python", "load_registry"]
