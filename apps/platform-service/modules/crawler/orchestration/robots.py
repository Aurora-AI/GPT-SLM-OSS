"""robots.txt resolution and caching helpers."""

from __future__ import annotations

import asyncio
import time
import urllib.parse
from dataclasses import dataclass
from typing import Dict

import aiohttp
from robotstxtparser import RobotExclusionRulesParser


@dataclass
class CachedRobots:
    expires_at: float
    parser: RobotExclusionRulesParser


class RobotsCache:
    """Caches robots.txt per host with a configurable TTL."""

    def __init__(self, ttl: int = 3600) -> None:
        self.ttl = ttl
        self._cache: Dict[str, CachedRobots] = {}
        self._lock = asyncio.Lock()

    async def _download(self, session: aiohttp.ClientSession, robots_url: str) -> str:
        try:
            async with session.get(robots_url, timeout=aiohttp.ClientTimeout(total=10)) as response:
                return await response.text()
        except Exception:
            # Allow everything when robots cannot be fetched.
            return "User-agent: *\nAllow: /\n"

    async def fetch(self, session: aiohttp.ClientSession, url: str) -> RobotExclusionRulesParser:
        """Return a parsed robots.txt descriptor for the URL's host."""

        parsed = urllib.parse.urlsplit(url)
        host = parsed.netloc
        scheme = parsed.scheme or "https"
        now = time.time()

        async with self._lock:
            cached = self._cache.get(host)
            if cached and cached.expires_at > now:
                return cached.parser

            robots_url = urllib.parse.urlunsplit((scheme, host, "/robots.txt", "", ""))
            text = await self._download(session, robots_url)
            parser = RobotExclusionRulesParser()
            parser.parse(text)
            self._cache[host] = CachedRobots(now + self.ttl, parser)
            return parser

    async def allowed(
        self,
        session: aiohttp.ClientSession,
        url: str,
        user_agent: str = "AuroraCrawler",
    ) -> bool:
        parser = await self.fetch(session, url)
        return parser.is_allowed(user_agent, url)

    async def crawl_delay(
        self,
        session: aiohttp.ClientSession,
        url: str,
        user_agent: str = "AuroraCrawler",
    ) -> float:
        parser = await self.fetch(session, url)
        delay = parser.get_crawl_delay(user_agent)
        return float(delay) if delay else 0.0
