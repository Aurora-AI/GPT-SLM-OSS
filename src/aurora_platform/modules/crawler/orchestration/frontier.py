"""URL frontier with per-domain politeness controls."""

from __future__ import annotations

import asyncio
import hashlib
import time
import urllib.parse
import os
from collections import deque, defaultdict
from dataclasses import dataclass
from typing import Deque, Dict, Iterable, Optional

from aiolimiter import AsyncLimiter


@dataclass
class DomainProfile:
    rate_per_second: float = 1.0
    crawl_delay: float = 0.0
    headers: Optional[Dict[str, str]] = None


@dataclass
class FrontierItem:
    url: str
    depth: int = 0


class Frontier:
    """FIFO frontier with dedupe and per-domain rate limiting."""

    def __init__(self, rate_per_domain: float = 1.0, burst: int = 1) -> None:
        self._queue: Deque[FrontierItem] = deque()
        self._seen: set[str] = set()
        self._limiters: Dict[str, AsyncLimiter] = defaultdict(
            lambda: AsyncLimiter(max_rate=rate_per_domain, time_period=1)
        )
        self._next_slot: Dict[str, float] = defaultdict(float)
        self._profiles: Dict[str, DomainProfile] = {}
        self.default_profile = DomainProfile(rate_per_second=rate_per_domain)
        self.burst = burst
        self._lock = asyncio.Lock()
        self._dedupe_by_depth = os.getenv("CRAWLER_DEDUPE_BY_DEPTH", "0") == "1"

    @staticmethod
    def _host(url: str) -> str:
        return urllib.parse.urlsplit(url).netloc

    @staticmethod
    def _key(url: str) -> str:
        return hashlib.sha256(url.encode("utf-8")).hexdigest()

    def update_profile(self, host: str, profile: DomainProfile) -> None:
        self._profiles[host] = profile
        self._limiters[host] = AsyncLimiter(
            max_rate=profile.rate_per_second or self.default_profile.rate_per_second,
            time_period=1,
        )

    def profile_for(self, url: str) -> DomainProfile:
        return self._profiles.get(self._host(url), self.default_profile)

    def enqueue(self, url: str, *, depth: int = 0) -> bool:
        key_base = url if not self._dedupe_by_depth else f"{url}|{depth}"
        key = self._key(key_base)
        if key in self._seen:
            return False
        self._seen.add(key)
        self._queue.append(FrontierItem(url=url, depth=depth))
        return True

    def enqueue_many(self, urls: Iterable[str], *, depth: int = 0) -> int:
        inserted = 0
        for url in urls:
            if self.enqueue(url, depth=depth):
                inserted += 1
        return inserted

    def size(self) -> int:
        return len(self._queue)

    async def acquire_slot(self, url: str, extra_delay: float = 0.0) -> None:
        host = self._host(url)
        profile = self.profile_for(url)
        limiter = self._limiters[host]

        await limiter.acquire()

        now = time.time()
        wait_until = max(self._next_slot[host], now)
        sleep_for = wait_until - now
        if sleep_for > 0:
            await asyncio.sleep(sleep_for)

        delay = max(extra_delay, profile.crawl_delay)
        if delay > 0:
            await asyncio.sleep(delay)

        self._next_slot[host] = time.time()

    def dequeue(self) -> Optional[FrontierItem]:
        try:
            return self._queue.popleft()
        except IndexError:
            return None
