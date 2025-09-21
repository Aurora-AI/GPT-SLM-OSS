"""IO utilities for crawler modules."""

from __future__ import annotations

import random
import time
import os
from typing import Dict, Optional, Tuple

import requests

DEFAULT_UA = os.getenv(
    "AURORA_CRAWLER_UA", "AuroraCrawler/1.0 (+https://aurora.local)"
)

_TRANSIENT_STATUSES = {429, 500, 502, 503, 504}


def _build_timeout(timeout: int | Tuple[int, int]) -> Tuple[int, int]:
    if isinstance(timeout, tuple):
        return timeout
    # allow callers to pass a single integer representing the read timeout
    return (5, timeout)


def fetch_url(
    url: str,
    *,
    timeout: int | Tuple[int, int] = 20,
    headers: Optional[Dict[str, str]] = None,
    max_retries: int = 3,
    backoff_base: float = 0.5,
) -> bytes:
    """Fetch ``url`` with polite defaults, retrying transient errors."""

    hdrs: Dict[str, str] = {
        "User-Agent": DEFAULT_UA,
        "Accept-Language": "en-US,en;q=0.8",
    }
    if headers:
        hdrs.update(headers)

    connect_timeout, read_timeout = _build_timeout(timeout)

    for attempt in range(max_retries + 1):
        try:
            response = requests.get(
                url,
                headers=hdrs,
                timeout=(connect_timeout, read_timeout),
            )
            if response.status_code in _TRANSIENT_STATUSES:
                response.raise_for_status()
            response.raise_for_status()
            return response.content
        except Exception:
            if attempt >= max_retries:
                raise
            sleep_for = (2 ** attempt) * backoff_base + random.uniform(0, 0.5)
            time.sleep(sleep_for)
