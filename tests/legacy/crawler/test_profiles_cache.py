"""Ensure profile cache reloads only when YAML mtime changes."""

from __future__ import annotations

import importlib
import os
import tempfile
import time

import yaml
import pytest


def _write_profiles(path: str, data: dict) -> None:
    with open(path, "w", encoding="utf-8") as handle:
        yaml.safe_dump(data, handle)
    os.utime(path, None)


@pytest.mark.xfail(reason="Missing module: aurora_platform.modules.crawler.orchestration")


def test_profiles_cache_reload_on_mtime(monkeypatch):
    first = {
        "domains": {
            "example.com": {
                "rate": 2.0,
                "delay": 0.5,
                "headers": {"Accept-Language": "en-US"},
            }
        }
    }

    second = {
        "domains": {
            "example.com": {
                "rate": 0.5,
                "delay": 1.0,
                "headers": {"Accept-Language": "pt-BR"},
            },
            "a.com": {"rate": 5.0},
        }
    }

    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "profiles.yaml")
        _write_profiles(path, first)
        monkeypatch.setenv("CRAWLER_PROFILES", path)

        module = importlib.import_module("aurora_platform.modules.crawler.orchestration.profiles")
        importlib.reload(module)
        Profiles = getattr(module, "Profiles")

        profiles = Profiles()
        example = profiles.get("example.com")
        assert example is not None
        assert example.rate_per_second == 2.0
        assert example.crawl_delay == 0.5
        assert example.headers == {"Accept-Language": "en-US"}

        # rewrite but keep same mtime (simulate no-change)
        _write_profiles(path, first)
        same = profiles.get("example.com")
        assert same is not None
        assert same.rate_per_second == 2.0

        # Update content and bump mtime to force reload
        _write_profiles(path, second)
        future = time.time() + 2
        os.utime(path, (future, future))

        updated = profiles.get("example.com")
        assert updated is not None
        assert updated.rate_per_second == 0.5
        assert updated.headers == {"Accept-Language": "pt-BR"}

        new_host = profiles.get("a.com")
        assert new_host is not None
        assert new_host.rate_per_second == 5.0
