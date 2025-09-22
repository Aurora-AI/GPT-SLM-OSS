"""OpenTelemetry tracing bootstrap for crawler components."""

from __future__ import annotations

from threading import Lock

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter

_LOCK = Lock()
_INITIALISED = False


def _ensure_provider() -> None:
    global _INITIALISED
    if _INITIALISED:
        return
    with _LOCK:
        if _INITIALISED:
            return
        provider = TracerProvider()
        provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))
        trace.set_tracer_provider(provider)
        _INITIALISED = True


def get_tracer(name: str = "aurora.crawler"):
    _ensure_provider()
    return trace.get_tracer(name)


class _NoopSpan:
    def __enter__(self):
        return None

    def __exit__(self, exc_type, exc, tb):
        return False


def start_span(name: str = "unnamed"):
    """Context manager compatible helper used by pipeline code during tests.

    This is intentionally lightweight and uses the real tracer when available,
    otherwise falls back to a no-op context manager to avoid heavy runtime
    dependencies in collection.
    """
    try:
        tracer = get_tracer()
        return tracer.start_as_current_span(name)
    except Exception:
        return _NoopSpan()
