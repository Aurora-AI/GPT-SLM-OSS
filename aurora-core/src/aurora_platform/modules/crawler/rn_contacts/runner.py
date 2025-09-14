"""Minimal runner proxy for rn_contacts that exposes `crawl` coroutine.

This file proxies to `runner_helpers.crawl` which is a lightweight stub used in tests.
"""

from .runner_helpers import crawl  # re-export

__all__ = ["crawl"]
