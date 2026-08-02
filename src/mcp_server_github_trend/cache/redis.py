"""Redis cache backend."""

from __future__ import annotations

from typing import Any

from mcp_server_github_trend.cache.base import CacheBackend


class RedisCache(CacheBackend):
    """Redis-backed cache."""

    def __init__(self, ttl: int, url: str | None = None) -> None:
        super().__init__(ttl)
        try:
            import redis.asyncio as aioredis
        except ImportError as exc:
            raise ImportError("redis extra is required for Redis cache") from exc

        self._redis = aioredis.from_url(url or "redis://localhost:6379")

    async def get(self, key: str) -> Any | None:
        import pickle

        value = await self._redis.get(key)
        if value is None:
            return None
        return pickle.loads(value)

    async def set(self, key: str, value: Any) -> None:
        import pickle

        await self._redis.setex(key, self.ttl, pickle.dumps(value))

    async def clear(self) -> None:
        await self._redis.flushdb()
