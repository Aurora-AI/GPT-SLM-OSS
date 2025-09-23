"""Compatibility shim: expose observability under the canonical module name.

Some code imports `aurora_platform.modules.crawler.util.observability` while
the repo-local tree used the short name `obs.py`. This shim re-exports the
expected symbols from `obs`.
"""

from .obs import COUNTERS, METRICS, inc, timed  # type: ignore

__all__ = ["COUNTERS", "METRICS", "inc", "timed"]
