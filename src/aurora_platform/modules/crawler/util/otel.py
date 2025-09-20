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
