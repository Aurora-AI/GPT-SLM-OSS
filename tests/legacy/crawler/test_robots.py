import pytest

try:
    from aurora_platform.modules.crawler.orchestration.robots import (  # noqa: F401
        RobotsCache,
    )
except ImportError:
    RobotsCache = None


@pytest.mark.xfail(reason="Missing module: aurora_platform.modules.crawler.orchestration")
@pytest.mark.asyncio
async def test_robots_allow_and_delay(monkeypatch):
    if RobotsCache is None:
        pytest.skip("Module not available")

    async def fake_download(self, session, robots_url):  # pragma: no cover - patched in test
        return """User-agent: *\nDisallow: /private\nCrawl-delay: 2\n"""

    cache = RobotsCache(ttl=1)
    monkeypatch.setattr(RobotsCache, "_download", fake_download)

    allowed = await cache.allowed(None, "https://example.com/open")
    disallowed = await cache.allowed(None, "https://example.com/private/secret")
    delay = await cache.crawl_delay(None, "https://example.com/doc")

    assert allowed is True
    assert disallowed is False
    assert delay == pytest.approx(2.0)
