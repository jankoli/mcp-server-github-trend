"""Cache backends."""

from __future__ import annotations

from mcp_server_github_trend.cache.base import CacheBackend
from mcp_server_github_trend.cache.disk import DiskCache
from mcp_server_github_trend.cache.memory import MemoryCache


def create_cache(backend: str, ttl: int, **kwargs: object) -> CacheBackend:
    """Factory for cache backends."""
    if backend == "memory":
        return MemoryCache(ttl=ttl)
    if backend == "disk":
        path = kwargs.get("path")
        if not isinstance(path, (str, type(None))):
            raise TypeError("disk cache requires a string path")
        return DiskCache(ttl=ttl, path=path)
    if backend == "redis":
        url = kwargs.get("url")
        if not isinstance(url, (str, type(None))):
            raise TypeError("redis cache requires a string url")
        from mcp_server_github_trend.cache.redis import RedisCache

        return RedisCache(ttl=ttl, url=url)
    raise ValueError(f"Unknown cache backend: {backend}")


__all__ = ["CacheBackend", "MemoryCache", "DiskCache", "create_cache"]
