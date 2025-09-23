"""Minimal observability helpers for crawler modules."""

from __future__ import annotations

import time
from collections import defaultdict
from typing import Any, Callable, DefaultDict, List

METRICS: DefaultDict[str, List[float]] = defaultdict(list)
COUNTERS: DefaultDict[str, int] = defaultdict(int)


def timed(stage: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Decorator capturing execution time for the given stage."""

    def wrap(fn: Callable[..., Any]) -> Callable[..., Any]:
        def inner(*args: Any, **kwargs: Any) -> Any:
            start = time.perf_counter()
            try:
                return fn(*args, **kwargs)
            finally:
                elapsed_ms = (time.perf_counter() - start) * 1000.0
                METRICS[f"{stage}.ms"].append(elapsed_ms)

        return inner

    return wrap


def inc(name: str, n: int = 1) -> None:
    """Increment counter by `n`."""

    COUNTERS[name] += n
