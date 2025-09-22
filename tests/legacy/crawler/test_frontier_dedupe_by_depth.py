import importlib
import pytest


def _reload_frontier():
    mod = importlib.import_module("aurora_platform.modules.crawler.orchestration.frontier")
    return importlib.reload(mod)


@pytest.mark.xfail(reason="Missing module: aurora_platform.modules.crawler.orchestration")


def test_frontier_dedupe_by_depth(monkeypatch):
    monkeypatch.setenv("CRAWLER_DEDUPE_BY_DEPTH", "1")
    mod = _reload_frontier()
    frontier_cls = getattr(mod, "Frontier")

    frontier = frontier_cls(rate_per_domain=100.0)
    assert frontier.enqueue("https://example.com/a", depth=0)
    assert frontier.enqueue("https://example.com/a", depth=1)
    assert frontier.size() == 2


@pytest.mark.xfail(reason="Missing module: aurora_platform.modules.crawler.orchestration")


def test_frontier_default_dedupe(monkeypatch):
    monkeypatch.delenv("CRAWLER_DEDUPE_BY_DEPTH", raising=False)
    mod = _reload_frontier()
    frontier_cls = getattr(mod, "Frontier")

    frontier = frontier_cls(rate_per_domain=100.0)
    assert frontier.enqueue("https://example.com/a", depth=0)
    assert not frontier.enqueue("https://example.com/a", depth=1)
    assert frontier.size() == 1
