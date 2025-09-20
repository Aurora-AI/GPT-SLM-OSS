"""In-memory observability primitives for the crawler pipeline."""

from __future__ import annotations

import time
from collections import defaultdict
from typing import Any, Callable, Dict, List

METRICS: Dict[str, List[float]] = defaultdict(list)
COUNTERS: Dict[str, int] = defaultdict(int)

try:  # pragma: no cover - optional dependencies
    from .prom import observe_stage as _observe_stage, inc as _prom_inc
except Exception:  # pragma: no cover

    def _observe_stage(stage: str, ms: float) -> None:
        return None

    def _prom_inc(name: str, n: int = 1) -> None:
        return None


def timed(stage: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Decorator that records execution time (milliseconds) for a stage."""

    def wrap(fn: Callable[..., Any]) -> Callable[..., Any]:
        def inner(*args: Any, **kwargs: Any) -> Any:
            start = time.perf_counter()
            try:
                return fn(*args, **kwargs)
            finally:
                METRICS[f"{stage}.duration_ms"].append((time.perf_counter() - start) * 1000.0)
                _observe_stage(stage, METRICS[f"{stage}.duration_ms"][-1])

        return inner

    return wrap


def inc(name: str, n: int = 1) -> None:
    """Increment a counter by ``n`` (defaults to 1)."""

    COUNTERS[name] += n
    _prom_inc(name, n)


__all__ = ["timed", "inc", "METRICS", "COUNTERS"]
