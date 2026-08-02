"""In-memory TTL cache."""

from __future__ import annotations

import time
from typing import Any

from mcp_server_github_trend.cache.base import CacheBackend


class MemoryCache(CacheBackend):
    """Thread-safe in-memory cache with TTL."""

    def __init__(self, ttl: int) -> None:
        super().__init__(ttl)
        self._store: dict[str, tuple[Any, float]] = {}

    async def get(self, key: str) -> Any | None:
        entry = self._store.get(key)
        if entry is None:
            return None
        value, expires_at = entry
        if time.time() > expires_at:
            self._store.pop(key, None)
            return None
        return value

    async def set(self, key: str, value: Any) -> None:
        self._store[key] = (value, time.time() + self.ttl)

    async def clear(self) -> None:
        self._store.clear()
