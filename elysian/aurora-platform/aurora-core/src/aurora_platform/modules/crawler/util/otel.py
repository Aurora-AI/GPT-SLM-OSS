"""OpenTelemetry helpers for the crawler pipeline.

If OpenTelemetry is not installed, the helpers degrade to no-ops so they can be
used unconditionally throughout the codebase.
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import Dict, Iterator, Optional

try:  # pragma: no cover - only executed when OTEL is installed
    from opentelemetry import trace  # type: ignore
    from opentelemetry.sdk.trace import TracerProvider  # type: ignore
    from opentelemetry.sdk.trace.export import (  # type: ignore
        BatchSpanProcessor,
        ConsoleSpanExporter,
    )
except Exception:  # pragma: no cover - fallback no-op implementation

    @contextmanager
    def start_span(name: str, attributes: Optional[Dict[str, object]] = None) -> Iterator[None]:
        yield

else:
    if not isinstance(trace.get_tracer_provider(), TracerProvider):
        provider = TracerProvider()
        provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))
        trace.set_tracer_provider(provider)

    _TRACER = trace.get_tracer("aurora.crawler")

    @contextmanager
    def start_span(name: str, attributes: Optional[Dict[str, object]] = None) -> Iterator[None]:
        with _TRACER.start_as_current_span(name, attributes=attributes or {}):
            yield


__all__ = ["start_span"]


def get_tracer(name: str = "aurora.crawler"):
    """Return a tracer compatible object.

    If OpenTelemetry is available, return the real tracer. Otherwise return a
    lightweight no-op tracer exposing start_as_current_span as a context manager.
    """
    try:
        from opentelemetry import trace  # type: ignore

        return trace.get_tracer(name)
    except Exception:

        # no-op tracer that supports start_as_current_span
        class _NoOpTracer:
            @contextmanager
            def start_as_current_span(self, *args, **kwargs):
                yield

        return _NoOpTracer()
