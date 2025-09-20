"""High-level crawl runner orchestrating frontier, politeness, and extraction."""

from __future__ import annotations

import asyncio
import os
import signal
import time
from typing import Iterable, List, Optional

import aiohttp
from urllib.parse import urljoin, urlsplit

from ..persist.sink import PersistOptions, persist_markdown
from ..util.prom import C_ERRORS, C_PAGES, G_INFLIGHT, H_EXTRACT
from ..util.otel import get_tracer
from ..webdom.extractor import extract_url_to_markdown
from .fetcher import fetch
from .frontier import Frontier
from .profiles import Profiles
from .robots import RobotsCache

MAX_DEPTH = int(os.getenv("CRAWLER_MAX_DEPTH", "1"))
ALLOW_DISCOVERY = os.getenv("CRAWLER_DISCOVERY", "0") == "1"
PAGE_LINK_CAP = int(os.getenv("CRAWLER_MAX_LINKS_PER_PAGE", "200"))
DOMAIN_WHITELIST = {
    domain.strip() for domain in os.getenv("CRAWLER_DOMAIN_WHITELIST", "").split(",") if domain.strip()
}

_S3_BUCKET = os.getenv("CRAWLER_S3_BUCKET")
PERSIST_OPTIONS = (
    PersistOptions(
        s3_bucket=_S3_BUCKET,
        s3_prefix=os.getenv("CRAWLER_S3_PREFIX", "crawler"),
        s3_region=os.getenv("CRAWLER_S3_REGION"),
    )
    if _S3_BUCKET
    else None
)

PROFILES = Profiles()

BASE_HEADERS = {
    "User-Agent": "AuroraCrawler/1.0 (+https://aurora.ai)",
    "Accept-Language": "en-US,en;q=0.8",
}

_STOP = False


def _handle_shutdown(*_args: object) -> None:  # pragma: no cover - signal path
    global _STOP
    _STOP = True


signal.signal(signal.SIGTERM, _handle_shutdown)
signal.signal(signal.SIGINT, _handle_shutdown)


async def _extract(url: str, html: bytes, depth: int):
    tracer = get_tracer()
    start = time.perf_counter()
    with tracer.start_as_current_span("extract.web", attributes={"url": url, "depth": depth}):
        document = await asyncio.to_thread(extract_url_to_markdown, url, html=html)
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    H_EXTRACT.labels(kind="html").observe(elapsed_ms)
    C_PAGES.labels(kind="html").inc()
    return document


async def worker(
    name: str,
    frontier: Frontier,
    robots: RobotsCache,
    session: aiohttp.ClientSession,
    discover_links: bool = False,
) -> None:
    tracer = get_tracer()
    prev_host: Optional[str] = None
    while not _STOP:
        item = frontier.dequeue()
        if item is None:
            await asyncio.sleep(0.05)
            continue
        url = item.url
        host = urlsplit(url).netloc
        profile_override = PROFILES.get(host)
        if profile_override:
            frontier.update_profile(host, profile_override)

        G_INFLIGHT.inc()
        try:
            with tracer.start_as_current_span(
                "crawler.task",
                attributes={"url": url, "worker": name, "depth": item.depth},
            ) as span:
                profile = frontier.profile_for(url)
                if not await robots.allowed(session, url):
                    C_ERRORS.labels(where="robots", type="disallow").inc()
                    continue

                delay = await robots.crawl_delay(session, url)
                await frontier.acquire_slot(url, extra_delay=delay)

                if host != prev_host:
                    session.headers.clear()
                    session.headers.update(BASE_HEADERS)
                    prev_host = host

                # Clean non-base headers then apply overrides if present.
                for key in list(session.headers.keys()):
                    if key not in BASE_HEADERS:
                        del session.headers[key]
                if profile.headers:
                    session.headers.update(profile.headers)

                metadata, body = await fetch(session, url, headers=dict(session.headers))
                content_type = metadata["headers"].get("Content-Type", "")
                if "text/html" not in content_type:
                    C_ERRORS.labels(where="worker", type="unsupported_mime").inc()
                    continue

                document = await _extract(url, body, item.depth)

                metadata = {
                    "url": url,
                    "title": document.title,
                    "trace_id": document.trace_id,
                    "length": len(document.text_md),
                    "links": len(document.links),
                }
                persist_markdown(document.text_md, metadata, options=PERSIST_OPTIONS)

                if (
                    discover_links
                    and ALLOW_DISCOVERY
                    and document.links
                    and item.depth < MAX_DEPTH
                ):
                    base_parts = urlsplit(url)
                    base = f"{base_parts.scheme}://{base_parts.netloc}"
                    inserted = 0
                    for href in sorted(set(document.links or [])):
                        if PAGE_LINK_CAP and inserted >= PAGE_LINK_CAP:
                            break
                        next_url = urljoin(base, href)
                        if not next_url.startswith(("http://", "https://")):
                            continue
                        host = urlsplit(next_url).netloc
                        if DOMAIN_WHITELIST and host not in DOMAIN_WHITELIST:
                            continue
                        if frontier.enqueue(next_url, depth=item.depth + 1):
                            inserted += 1
                    span.set_attribute("enqueue.count", inserted)
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # pragma: no cover - network issues hard to predict
            C_ERRORS.labels(where="worker", type=type(exc).__name__).inc()
        finally:
            G_INFLIGHT.dec()


async def run(
    seed_urls: Iterable[str],
    *,
    concurrency: int = 4,
    run_seconds: Optional[float] = 5.0,
    discover_links: bool = False,
    session_headers: Optional[dict] = None,
) -> None:
    global _STOP
    _STOP = False

    frontier = Frontier()
    robots = RobotsCache(ttl=1800)
    for url in seed_urls:
        frontier.enqueue(url, depth=0)

    timeout = aiohttp.ClientTimeout(total=30)
    headers = session_headers or {}

    async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
        tasks: List[asyncio.Task[None]] = []
        for idx in range(concurrency):
            task = asyncio.create_task(
                worker(f"w{idx}", frontier, robots, session, discover_links=discover_links)
            )
            tasks.append(task)

        try:
            deadline = time.perf_counter() + run_seconds if run_seconds is not None else None
            while not _STOP:
                if deadline is not None and time.perf_counter() >= deadline:
                    break
                if frontier.size() == 0 and not discover_links:
                    break
                await asyncio.sleep(0.1)
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
