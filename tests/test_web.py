"""Tests for the FastAPI web dashboard."""

from __future__ import annotations

from typing import Any
from unittest.mock import patch

import pytest
from httpx import ASGITransport, AsyncClient

from mcp_server_github_trend.config import Settings
from mcp_server_github_trend.web import create_web_app


@pytest.fixture
def web_app(settings: Settings) -> Any:
    return create_web_app(settings)


async def test_health_endpoint(web_app: Any) -> None:
    async with AsyncClient(transport=ASGITransport(app=web_app), base_url="http://test") as client:
        response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


async def test_root_endpoint(web_app: Any) -> None:
    async with AsyncClient(transport=ASGITransport(app=web_app), base_url="http://test") as client:
        response = await client.get("/")
    assert response.status_code == 200
    assert response.json()["name"] == "MCP Open-Source Super Agent"


async def test_metrics_disabled(web_app: Any, settings: Settings) -> None:
    settings.metrics_enabled = False
    app = create_web_app(settings)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/metrics")
    assert response.status_code == 404


async def test_analyze_endpoint(web_app: Any, sample_analysis: Any) -> None:
    with patch(
        "mcp_server_github_trend.web.RepositoryAnalyzer.analyze",
        return_value=sample_analysis,
    ):
        async with AsyncClient(
            transport=ASGITransport(app=web_app), base_url="http://test"
        ) as client:
            response = await client.get("/analyze/owner/sample")
    assert response.status_code == 200
    assert response.json()["repository"]["full_name"] == "owner/sample"
