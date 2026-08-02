"""Tests for cache backends."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from mcp_server_github_trend.cache import create_cache
from mcp_server_github_trend.cache.base import CacheBackend


async def _roundtrip(cache: CacheBackend) -> None:
    await cache.set("key", {"value": 42})
    result = await cache.get("key")
    assert result == {"value": 42}

    await cache.clear()
    assert await cache.get("key") is None


async def test_memory_cache(settings: Any) -> None:
    cache = create_cache("memory", ttl=60)
    await _roundtrip(cache)


async def test_memory_cache_ttl_expires(settings: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    import time

    cache = create_cache("memory", ttl=1)
    await cache.set("key", "value")
    assert await cache.get("key") == "value"

    original_time = time.time()
    monkeypatch.setattr(time, "time", lambda: original_time + 2)
    assert await cache.get("key") is None


async def test_disk_cache(tmp_path: Path) -> None:
    cache = create_cache("disk", ttl=60, path=str(tmp_path / "disk_cache"))
    await _roundtrip(cache)


async def test_create_cache_unknown_backend() -> None:
    with pytest.raises(ValueError, match="Unknown cache backend"):
        create_cache("postgres", ttl=60)


async def test_create_cache_disk_requires_string_path() -> None:
    with pytest.raises(TypeError, match="disk cache requires a string path"):
        create_cache("disk", ttl=60, path=123)


async def test_create_cache_redis_requires_string_url() -> None:
    with pytest.raises(TypeError, match="redis cache requires a string url"):
        create_cache("redis", ttl=60, url=123)
