"""Shared pytest fixtures."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
import respx

from mcp_server_github_trend.cache import create_cache
from mcp_server_github_trend.config import Settings, set_settings
from mcp_server_github_trend.github_client import GitHubClient
from mcp_server_github_trend.models import (
    AnalysisReport,
    Contributor,
    HealthDimensions,
    License,
    Release,
    Repository,
    RepositoryHealth,
    RepositoryOwner,
)


@pytest.fixture(autouse=True)
def _reset_settings(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Isolate settings and environment for every test."""
    monkeypatch.delenv("OSS_AGENT_GITHUB_TOKEN", raising=False)
    monkeypatch.setenv("OSS_AGENT_CACHE_DISK_PATH", str(tmp_path / "cache"))
    monkeypatch.setenv("OSS_AGENT_EXECUTION_WORK_DIR", str(tmp_path / "workspace"))
    set_settings(
        Settings(
            github_token=None,
            cache_backend="memory",
            cache_disk_path=tmp_path / "cache",
            execution_work_dir=tmp_path / "workspace",
            execution_enabled=False,
        )
    )


@pytest.fixture
def settings() -> Settings:
    return Settings()


@pytest.fixture
def memory_cache(settings: Settings) -> Any:
    cache = create_cache("memory", settings.cache_ttl)
    return cache


@pytest.fixture
def github_client(settings: Settings, memory_cache: Any) -> GitHubClient:
    return GitHubClient(settings, cache=memory_cache)


@pytest.fixture
def github_api() -> respx.MockRouter:
    with respx.mock(base_url="https://api.github.com", assert_all_called=False) as router:
        yield router


@pytest.fixture
def sample_repository() -> Repository:
    return Repository(
        id=1,
        node_id="node_1",
        name="sample",
        full_name="owner/sample",
        owner=RepositoryOwner(login="owner", id=1),
        description="A sample repository",
        html_url="https://github.com/owner/sample",
        stargazers_count=1000,
        watchers_count=100,
        forks_count=100,
        open_issues_count=10,
        language="Python",
        topics=["python", "sample"],
        license=License(name="MIT License", spdx_id="MIT"),
        created_at=datetime(2020, 1, 1, tzinfo=UTC),
        updated_at=datetime(2024, 1, 1, tzinfo=UTC),
        pushed_at=datetime(2024, 1, 1, tzinfo=UTC),
        archived=False,
        fork=False,
    )


@pytest.fixture
def sample_analysis(sample_repository: Repository) -> AnalysisReport:
    return AnalysisReport(
        repository=sample_repository,
        health=RepositoryHealth(
            score=85,
            grade="B",
            dimensions=HealthDimensions(
                popularity=80.0,
                maintenance=85.0,
                community=70.0,
                quality=90.0,
                documentation=88.0,
            ),
            summary="Healthy project",
            warnings=[],
        ),
        languages={"Python": 95.0, "Shell": 5.0},
        top_contributors=[Contributor(login="alice", id=1, contributions=50)],
        recent_releases=[
            Release(
                id=1,
                tag_name="v1.0.0",
                name="v1.0.0",
                html_url="https://github.com/owner/sample/releases/v1.0.0",
                published_at=datetime(2024, 1, 1, tzinfo=UTC),
            )
        ],
        readme_summary="Sample README summary.",
        detected_stack=["python"],
        setup_complexity="simple",
        risk_flags=[],
    )
