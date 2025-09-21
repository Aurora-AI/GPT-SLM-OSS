"""Domain profile loader with cached reloads keyed by file mtime."""

from __future__ import annotations

import os
import threading
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

import yaml

from .frontier import DomainProfile


class Profiles:
    """Provides per-host crawl overrides backed by a YAML file."""

    _CACHE_LOCK = threading.Lock()
    _CACHE: Dict[str, Tuple[float, Dict[str, DomainProfile]]] = {}

    def __init__(self, path: Optional[str] = None) -> None:
        self.path = path or os.getenv("CRAWLER_PROFILES", "")
        self._profiles: Dict[str, DomainProfile] = {}
        self._mtime: float = 0.0
        self._load(force=True)

    def _parse(self, raw: dict) -> Dict[str, DomainProfile]:
        domains = raw.get("domains", {}) if isinstance(raw, dict) else {}
        parsed: Dict[str, DomainProfile] = {}
        for host, cfg in domains.items():
            if not isinstance(cfg, dict):
                continue
            parsed[host] = DomainProfile(
                rate_per_second=float(cfg.get("rate", 1.0)),
                crawl_delay=float(cfg.get("delay", 0.0)),
                headers=cfg.get("headers") or None,
            )
        return parsed

    def _load(self, *, force: bool) -> None:
        if not self.path or not os.path.exists(self.path):
            self._profiles = {}
            self._mtime = 0.0
            return

        mtime = os.path.getmtime(self.path)
        if not force and mtime == self._mtime:
            return

        with self._CACHE_LOCK:
            cached = self._CACHE.get(self.path)
            if cached and not force and cached[0] == mtime:
                self._mtime, self._profiles = cached
                return

            with open(self.path, "r", encoding="utf-8") as handle:
                raw = yaml.safe_load(handle) or {}
            parsed = self._parse(raw)
            self._profiles = parsed
            self._mtime = mtime
            self._CACHE[self.path] = (mtime, parsed)

    def get(self, host: str) -> Optional[DomainProfile]:
        self._load(force=False)
        return self._profiles.get(host)

    def maybe_reload(self) -> None:
        self._load(force=False)

    def reload(self) -> None:
        self._load(force=True)
