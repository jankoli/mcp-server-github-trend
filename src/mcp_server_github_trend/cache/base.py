"""Cache backend interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class CacheBackend(ABC):
    """Abstract cache backend."""

    def __init__(self, ttl: int) -> None:
        self.ttl = ttl

    @abstractmethod
    async def get(self, key: str) -> Any | None:
        """Retrieve a cached value."""

    @abstractmethod
    async def set(self, key: str, value: Any) -> None:
        """Store a value in the cache."""

    @abstractmethod
    async def clear(self) -> None:
        """Clear all cached values."""

    @staticmethod
    def _make_key(parts: tuple[str, ...]) -> str:
        return "::".join(parts)
