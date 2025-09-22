"""Prometheus helpers and /metrics router for the crawler service."""

from __future__ import annotations

from typing import Any

try:  # pragma: no cover - optional dependency wiring
    from fastapi import APIRouter, Response  # type: ignore
    from prometheus_client import (  # type: ignore
        CONTENT_TYPE_LATEST,
        Counter,
        Histogram,
        generate_latest,
    )
except Exception:  # pragma: no cover - fall back to no-op stubs
    APIRouter = None  # type: ignore

    class _NoOpCounter:
        def labels(self, **_: Any) -> "_NoOpCounter":
            return self

        def inc(self, *_: Any) -> None:
            return None

    class _NoOpHistogram(_NoOpCounter):
        def observe(self, *_: Any) -> None:
            return None

    router = None
    _COUNTER = _NoOpCounter()
    _HIST = _NoOpHistogram()

    def observe_stage(stage: str, ms: float) -> None:
        return None

    def inc(name: str, n: int = 1) -> None:
        return None

else:
    router = APIRouter()
    _COUNTER = Counter("crawler_counter", "Crawler counters", ["name"])
    _HIST = Histogram("crawler_stage_duration_ms",
                      "Stage duration in ms", ["stage"])

    @router.get("/metrics")
    def metrics_endpoint() -> Response:
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    def observe_stage(stage: str, ms: float) -> None:
        _HIST.labels(stage=stage).observe(ms)

    def inc(name: str, n: int = 1) -> None:
        _COUNTER.labels(name=name).inc(n)


# Backwards-compatible alias expected by some modules
# C_SINK is a Counter used for sink-related metrics
C_SINK = _COUNTER

__all__ = ["router", "observe_stage", "inc", "C_SINK"]

# Backwards-compatible metric aliases expected by older modules
try:
    # use the same underlying metrics where appropriate
    C_ERRORS = _COUNTER
    C_PAGES = _COUNTER
    G_INFLIGHT = _COUNTER
    H_EXTRACT = _HIST
    __all__.extend(["C_ERRORS", "C_PAGES", "G_INFLIGHT", "H_EXTRACT"])
except Exception:
    pass
