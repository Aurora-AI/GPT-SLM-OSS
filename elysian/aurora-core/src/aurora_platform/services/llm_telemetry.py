# -*- coding: utf-8 -*-
"""
Telemetria leve para adapters LLM: logs estruturados e span OTEL opcional.
Não adiciona dependências obrigatórias.
"""

import logging
from contextlib import contextmanager
from typing import Any, Dict, Optional

logger = logging.getLogger("aurora.llm")


def log_ok(
    provider: str,
    model: str,
    lat_ms: int,
    attempts: int = 1,
    extra: Optional[Dict[str, Any]] = None,
) -> None:
    payload = {
        "event": "llm_ok",
        "provider": provider,
        "model": model,
        "lat_ms": lat_ms,
        "attempts": attempts,
    }
    if extra:
        payload.update(extra)
    logger.info(payload)


def log_fail(provider: str, error: str, extra: Optional[Dict[str, Any]] = None) -> None:
    payload = {"event": "llm_fail", "provider": provider, "error": error}
    if extra:
        payload.update(extra)
    logger.warning(payload)


@contextmanager
def otel_span(name: str, attrs: Optional[Dict[str, Any]] = None):
    try:
        from opentelemetry import trace  # type: ignore

        tracer = trace.get_tracer("aurora.llm")
        with tracer.start_as_current_span(name) as span:  # type: ignore[attr-defined]
            if attrs:
                for k, v in attrs.items():
                    try:
                        span.set_attribute(k, v)  # type: ignore[attr-defined]
                    except Exception:
                        pass
            yield span
    except Exception:
        # Sem OTEL: não falha
        yield None
