"""Tests for the repository analyzer."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from unittest.mock import AsyncMock

import pytest

from mcp_server_github_trend.analyzer import RepositoryAnalyzer
from mcp_server_github_trend.models import (
    AnalysisReport,
    Contributor,
    License,
    Release,
    Repository,
    RepositoryOwner,
)


@pytest.fixture
def mock_github() -> Any:
    github = AsyncMock()
    github.get_repository.return_value = Repository(
        id=1,
        node_id="n1",
        name="repo",
        full_name="owner/repo",
        owner=RepositoryOwner(login="owner", id=1),
        description="desc",
        html_url="https://github.com/owner/repo",
        stargazers_count=10000,
        watchers_count=100,
        forks_count=500,
        open_issues_count=20,
        language="Python",
        topics=["python", "fastapi"],
        license=License(spdx_id="MIT"),
        created_at=datetime(2020, 1, 1, tzinfo=UTC),
        updated_at=datetime(2024, 6, 1, tzinfo=UTC),
        pushed_at=datetime(2024, 6, 1, tzinfo=UTC),
        archived=False,
        fork=False,
    )
    github.get_repository_languages.return_value = {"Python": 95.0, "Shell": 5.0}
    github.get_repository_contributors.return_value = [
        Contributor(login="alice", id=1, contributions=100),
        Contributor(login="bob", id=2, contributions=80),
    ]
    github.get_repository_releases.return_value = [
        Release(
            id=1,
            tag_name="v1.0.0",
            html_url="https://github.com/owner/repo/releases/v1.0.0",
            published_at=datetime(2024, 5, 1, tzinfo=UTC),
        )
    ]
    github.get_readme.return_value = "# Repo\nInstall with pip.\nUsage example."
    return github


async def test_analyze_returns_report(mock_github: Any) -> None:
    analyzer = RepositoryAnalyzer(mock_github)
    report = await analyzer.analyze("owner", "repo")

    assert isinstance(report, AnalysisReport)
    assert report.repository.full_name == "owner/repo"
    assert report.health.score > 0
    assert report.detected_stack
    assert "python" in report.detected_stack


def test_score_popularity(mock_github: Any) -> None:
    analyzer = RepositoryAnalyzer(mock_github)
    repo = Repository(
        id=1,
        node_id="n1",
        name="r",
        full_name="o/r",
        owner=RepositoryOwner(login="o", id=1),
        html_url="https://github.com/o/r",
        stargazers_count=100000,
        watchers_count=1,
        forks_count=10000,
        open_issues_count=1,
        created_at=datetime(2020, 1, 1, tzinfo=UTC),
        updated_at=datetime(2024, 1, 1, tzinfo=UTC),
    )
    score = analyzer._score_popularity(repo)
    assert score > 90


def test_score_to_grade() -> None:
    analyzer = RepositoryAnalyzer(AsyncMock())
    assert analyzer._score_to_grade(95) == "A"
    assert analyzer._score_to_grade(85) == "B"
    assert analyzer._score_to_grade(75) == "C"
    assert analyzer._score_to_grade(65) == "D"
    assert analyzer._score_to_grade(55) == "F"


def test_detect_stack(mock_github: Any) -> None:
    analyzer = RepositoryAnalyzer(mock_github)
    repo = Repository(
        id=1,
        node_id="n1",
        name="r",
        full_name="o/r",
        owner=RepositoryOwner(login="o", id=1),
        html_url="https://github.com/o/r",
        language="TypeScript",
        topics=["react", "nextjs"],
        created_at=datetime(2020, 1, 1, tzinfo=UTC),
        updated_at=datetime(2024, 1, 1, tzinfo=UTC),
    )
    stack = analyzer._detect_stack(repo, readme="# TS React App")
    assert "typescript" in stack
    assert "javascript" in stack


def test_compare_reports(sample_analysis: AnalysisReport) -> None:
    result = RepositoryAnalyzer.compare([sample_analysis], language="en")
    assert result["best"] == "owner/sample"
    assert len(result["ranked"]) == 1
