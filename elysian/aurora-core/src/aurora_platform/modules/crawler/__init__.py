"""Crawler package.

This file is written to behave as a namespace-friendly package so that
multiple source trees can contribute subpackages (for tests and incremental
repo layout). It still tries to import and expose `loaders` and `pipeline`
when available in the package path.
"""

from pkgutil import extend_path

# Allow this package to be extended by other `aurora_platform` source roots
__path__ = extend_path(__path__, __name__)

# Optional convenience imports when available
try:
    from . import loaders  # type: ignore
except Exception:
    loaders = None  # type: ignore

try:
    from . import pipeline  # type: ignore
except Exception:
    pipeline = None  # type: ignore

__all__ = [n for n in ("loaders", "pipeline") if locals().get(n) is not None]
