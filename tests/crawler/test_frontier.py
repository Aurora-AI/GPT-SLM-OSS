import asyncio
import time

import pytest

from aurora_platform.modules.crawler.orchestration.frontier import DomainProfile, Frontier


@pytest.mark.asyncio
async def test_frontier_enqueue_dedupe():
    frontier = Frontier(rate_per_domain=10.0)
    assert frontier.enqueue("https://example.com/a") is True
    assert frontier.enqueue("https://example.com/a") is False
    assert frontier.size() == 1


@pytest.mark.asyncio
async def test_frontier_acquire_slot_respects_delay():
    frontier = Frontier(rate_per_domain=100.0)
    frontier.default_profile.crawl_delay = 0.05
    start = time.perf_counter()
    await frontier.acquire_slot("https://example.com/a")
    elapsed = time.perf_counter() - start
    assert elapsed >= 0.045


@pytest.mark.asyncio
async def test_frontier_profile_override():
    frontier = Frontier(rate_per_domain=100.0)
    profile = DomainProfile(rate_per_second=2.0, crawl_delay=0.01)
    frontier.update_profile("example.com", profile)

    start = time.perf_counter()
    await frontier.acquire_slot("https://example.com/a")
    elapsed = time.perf_counter() - start
    assert elapsed >= 0.009
