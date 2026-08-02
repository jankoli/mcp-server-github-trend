"""Disk cache backend using diskcache."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from diskcache import Cache

from mcp_server_github_trend.cache.base import CacheBackend


class DiskCache(CacheBackend):
    """Persistent disk cache."""

    def __init__(self, ttl: int, path: str | None = None) -> None:
        super().__init__(ttl)
        self._path = Path(path) if path else Path(".cache/oss_agent")
        self._path.mkdir(parents=True, exist_ok=True)
        self._cache = Cache(str(self._path))

    async def get(self, key: str) -> Any | None:
        return self._cache.get(key, default=None)

    async def set(self, key: str, value: Any) -> None:
        self._cache.set(key, value, expire=self.ttl)

    async def clear(self) -> None:
        self._cache.clear()
