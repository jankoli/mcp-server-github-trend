"""FastAPI web dashboard and Prometheus metrics.

Provides a lightweight HTTP interface for health checks, metrics, and
interactive tool invocation. Metrics are exposed in Prometheus format
when enabled.
"""

from __future__ import annotations

import time
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from starlette.responses import Response

from mcp_server_github_trend.analyzer import RepositoryAnalyzer
from mcp_server_github_trend.cache import create_cache
from mcp_server_github_trend.config import Settings
from mcp_server_github_trend.github_client import GitHubClient
from mcp_server_github_trend.utils.logging import get_logger

logger = get_logger(__name__)

# Prometheus metrics
REQUEST_COUNT = Counter(
    "oss_agent_requests_total",
    "Total web requests",
    ["method", "endpoint", "status"],
)
REQUEST_LATENCY = Histogram(
    "oss_agent_request_duration_seconds",
    "Request latency",
    ["endpoint"],
)
TOOL_CALLS = Counter(
    "oss_agent_tool_calls_total",
    "Total tool invocations",
    ["tool_name"],
)


def create_web_app(settings: Settings) -> FastAPI:
    """Create and configure the FastAPI application."""
    cache = create_cache(
        settings.cache_backend,
        settings.cache_ttl,
        path=str(settings.cache_disk_path),
        url=settings.cache_redis_url,
    )
    github = GitHubClient(settings, cache=cache)
    analyzer = RepositoryAnalyzer(github)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> Any:
        yield {"github": github, "analyzer": analyzer}
        await github.close()

    app = FastAPI(
        title="MCP Open-Source Super Agent",
        description="Web dashboard for the open-source intelligence agent.",
        version="3.0.0",
        lifespan=lifespan,
    )

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok", "version": "3.0.0"}

    @app.get("/")
    async def root() -> dict[str, Any]:
        return {
            "name": "MCP Open-Source Super Agent",
            "version": "3.0.0",
            "endpoints": [
                "/health",
                "/metrics",
                "/analyze/{owner}/{repo}",
                "/search",
                "/trending",
            ],
        }

    @app.get("/metrics")
    async def metrics() -> Response:
        if not settings.metrics_enabled:
            raise HTTPException(status_code=404, detail="Metrics disabled")
        data = generate_latest()
        return Response(content=data, media_type=CONTENT_TYPE_LATEST)

    @app.get("/analyze/{owner}/{repo}")
    async def analyze_repo(
        owner: str,
        repo: str,
        lang: str = Query("zh", enum=["zh", "en"]),
    ) -> dict[str, Any]:
        start = time.time()
        try:
            report = await analyzer.analyze(owner, repo)
            REQUEST_COUNT.labels(method="GET", endpoint="/analyze", status="200").inc()
            return {
                "repository": report.repository.model_dump(),
                "health": report.health.model_dump(),
                "languages": report.languages,
                "stack": report.detected_stack,
                "setup_complexity": report.setup_complexity,
                "risk_flags": report.risk_flags,
                "language": lang,
            }
        except Exception as exc:  # noqa: BLE001
            REQUEST_COUNT.labels(method="GET", endpoint="/analyze", status="500").inc()
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        finally:
            REQUEST_LATENCY.labels(endpoint="/analyze").observe(time.time() - start)

    @app.get("/search")
    async def search(
        q: str,
        language: str | None = None,
        per_page: int = Query(10, ge=1, le=100),
        lang: str = Query("zh", enum=["zh", "en"]),
    ) -> dict[str, Any]:
        start = time.time()
        try:
            result = await github.search_repositories(q, language=language, per_page=per_page)
            REQUEST_COUNT.labels(method="GET", endpoint="/search", status="200").inc()
            return {
                "total_count": result.total_count,
                "repositories": [r.model_dump() for r in result.items],
                "language": lang,
            }
        except Exception as exc:  # noqa: BLE001
            REQUEST_COUNT.labels(method="GET", endpoint="/search", status="500").inc()
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        finally:
            REQUEST_LATENCY.labels(endpoint="/search").observe(time.time() - start)

    @app.get("/trending")
    async def trending(
        language: str | None = None,
        since: str = Query("weekly", enum=["daily", "weekly", "monthly"]),
        per_page: int = Query(10, ge=1, le=100),
        lang: str = Query("zh", enum=["zh", "en"]),
    ) -> dict[str, Any]:
        start = time.time()
        try:
            result = await github.get_trending_repositories(
                language=language,
                since=since,
                per_page=per_page,
            )
            REQUEST_COUNT.labels(method="GET", endpoint="/trending", status="200").inc()
            return {
                "total_count": result.total_count,
                "repositories": [r.model_dump() for r in result.items],
                "language": lang,
            }
        except Exception as exc:  # noqa: BLE001
            REQUEST_COUNT.labels(method="GET", endpoint="/trending", status="500").inc()
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        finally:
            REQUEST_LATENCY.labels(endpoint="/trending").observe(time.time() - start)

    return app
