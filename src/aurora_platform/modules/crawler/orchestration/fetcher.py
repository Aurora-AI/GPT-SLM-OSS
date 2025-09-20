"""Async HTTP fetcher with retries, backoff, and OpenTelemetry spans."""

from __future__ import annotations

import asyncio
import random
import time
import urllib.parse
from typing import Dict, Optional, Tuple

import aiohttp

from ..util.prom import C_ERRORS, H_FETCH
from ..util.otel import get_tracer

DEFAULT_HEADERS = {
    "User-Agent": "AuroraCrawler/1.0 (+https://aurora.ai)",
    "Accept-Language": "en-US,en;q=0.8",
}

_TRANSIENT_STATUSES = {429, 500, 502, 503, 504}


def _domain_from_url(url: str) -> str:
    return urllib.parse.urlsplit(url).netloc


def _timeout(total: int) -> aiohttp.ClientTimeout:
    return aiohttp.ClientTimeout(total=total)


def _merge_headers(custom: Optional[Dict[str, str]]) -> Dict[str, str]:
    headers = dict(DEFAULT_HEADERS)
    if custom:
        headers.update(custom)
    return headers


async def fetch(
    session: aiohttp.ClientSession,
    url: str,
    *,
    max_retries: int = 3,
    timeout: int = 20,
    headers: Optional[Dict[str, str]] = None,
) -> Tuple[Dict[str, str], bytes]:
    """Fetch ``url`` returning response metadata and body bytes."""

    tracer = get_tracer()
    domain = _domain_from_url(url)
    hdrs = _merge_headers(headers)

    for attempt in range(max_retries + 1):
        with tracer.start_as_current_span(
            "http.fetch",
            attributes={"url": url, "attempt": attempt},
        ):
            try:
                start = time.perf_counter()
                async with session.get(url, headers=hdrs, timeout=_timeout(timeout)) as response:
                    if response.status in _TRANSIENT_STATUSES:
                        raise aiohttp.ClientResponseError(
                            response.request_info,
                            response.history,
                            status=response.status,
                            message=f"transient status {response.status}",
                        )
                    body = await response.read()
                    elapsed_ms = (time.perf_counter() - start) * 1000.0
                    H_FETCH.labels(domain=domain or "").observe(elapsed_ms)
                    return (
                        {
                            "status": response.status,
                            "url": str(response.url),
                            "headers": dict(response.headers),
                        },
                        body,
                    )
            except Exception as exc:  # pragma: no cover - network failures hard to simulate
                if attempt >= max_retries:
                    C_ERRORS.labels(where="fetch", type=type(exc).__name__).inc()
                    raise
                await asyncio.sleep((2**attempt) + random.uniform(0, 0.5))

    raise RuntimeError("unreachable")
