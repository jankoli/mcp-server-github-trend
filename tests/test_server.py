"""Tests for the MCP server wrapper."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

from mcp_server_github_trend.config import Settings
from mcp_server_github_trend.models import Repository, RepositoryOwner
from mcp_server_github_trend.server import OSSAgentServer


@pytest.fixture
def server(settings: Settings) -> OSSAgentServer:
    return OSSAgentServer(settings)


async def test_list_tools(server: OSSAgentServer) -> None:
    result = await server._on_list_tools(None, None)
    names = [tool.name for tool in result.tools]
    assert "search_repositories" in names
    assert "analyze_repository" in names
    assert "solve_problem" in names


async def test_handle_search_repositories(server: OSSAgentServer) -> None:
    repo = Repository(
        id=1,
        node_id="n1",
        name="repo",
        full_name="owner/repo",
        owner=RepositoryOwner(login="owner", id=1),
        html_url="https://github.com/owner/repo",
        stargazers_count=100,
        forks_count=10,
        open_issues_count=5,
        created_at="2020-01-01T00:00:00Z",
        updated_at="2024-01-01T00:00:00Z",
    )
    mock_result = AsyncMock()
    mock_result.total_count = 1
    mock_result.items = [repo]

    with patch.object(server.github, "search_repositories", return_value=mock_result):
        text = await server._handle_search_repositories(
            {"query": "python", "language_output": "zh"}
        )
        assert "owner/repo" in text


async def test_handle_get_rate_limit(server: OSSAgentServer) -> None:
    with patch.object(
        server.github,
        "get_rate_limit",
        return_value={"resources": {"core": {"remaining": 30}}},
    ):
        text = await server._handle_get_rate_limit({})
        assert "30" in text


async def test_error_response(server: OSSAgentServer) -> None:
    result = server._error("something went wrong")
    assert result.is_error is True
    assert "something went wrong" in result.content[0].text
