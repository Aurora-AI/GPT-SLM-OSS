"""Prometheus metrics helpers for crawler modules."""

from __future__ import annotations

from fastapi import APIRouter, Response
from prometheus_client import (  # type: ignore
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)

router = APIRouter()

H_FETCH = Histogram(
    "crawler_fetch_ms",
    "HTTP fetch latency (ms)",
    labelnames=("domain",),
)
H_EXTRACT = Histogram(
    "crawler_extract_ms",
    "Extraction latency (ms)",
    labelnames=("kind",),
)
C_PAGES = Counter(
    "crawler_pages_total",
    "Pages processed",  # kind = html, pdf, etc
    labelnames=("kind",),
)
C_ERRORS = Counter(
    "crawler_errors_total",
    "Crawler errors by component",
    labelnames=("where", "type"),
)
G_INFLIGHT = Gauge(
    "crawler_inflight",
    "Number of in-flight crawl tasks",
)

C_SINK = Counter(
    "crawler_sink_total",
    "Persistence outcomes by destination",
    labelnames=("dest", "result"),
)


@router.get("/metrics")
def metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
