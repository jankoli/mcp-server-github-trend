"""Tests for the retry decorator."""

from __future__ import annotations

import httpx
import pytest

from mcp_server_github_trend.utils.retry import retry


async def test_retry_succeeds_eventually() -> None:
    attempts = 0

    @retry(max_retries=2, delay=0.0)
    async def flaky() -> str:
        nonlocal attempts
        attempts += 1
        if attempts < 2:
            raise httpx.HTTPStatusError(
                "boom",
                request=httpx.Request("GET", "https://example.com"),
                response=httpx.Response(500),
            )
        return "ok"

    assert await flaky() == "ok"
    assert attempts == 2


async def test_retry_exhausts_and_raises() -> None:
    attempts = 0

    @retry(max_retries=1, delay=0.0)
    async def always_fails() -> str:
        nonlocal attempts
        attempts += 1
        raise httpx.NetworkError("network down")

    with pytest.raises(httpx.NetworkError):
        await always_fails()
    assert attempts == 2  # initial + 1 retry
