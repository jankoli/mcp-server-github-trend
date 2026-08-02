"""Tests for the GitHub REST client."""

from __future__ import annotations

import respx
from httpx import Response

from mcp_server_github_trend.github_client import GitHubClient
from mcp_server_github_trend.models import Repository


async def test_search_repositories(
    github_api: respx.MockRouter, github_client: GitHubClient
) -> None:
    github_api.get("/search/repositories").mock(
        return_value=Response(
            200,
            json={
                "total_count": 1,
                "items": [
                    {
                        "id": 1,
                        "node_id": "n1",
                        "name": "repo",
                        "full_name": "owner/repo",
                        "owner": {"login": "owner", "id": 1},
                        "html_url": "https://github.com/owner/repo",
                        "stargazers_count": 100,
                        "forks_count": 10,
                        "open_issues_count": 5,
                        "created_at": "2020-01-01T00:00:00Z",
                        "updated_at": "2024-01-01T00:00:00Z",
                        "language": "Python",
                    }
                ],
            },
        )
    )

    result = await github_client.search_repositories("python web framework")
    assert result.total_count == 1
    assert len(result.items) == 1
    assert isinstance(result.items[0], Repository)
    assert result.items[0].full_name == "owner/repo"


async def test_get_repository(github_api: respx.MockRouter, github_client: GitHubClient) -> None:
    github_api.get("/repos/owner/repo").mock(
        return_value=Response(
            200,
            json={
                "id": 1,
                "node_id": "n1",
                "name": "repo",
                "full_name": "owner/repo",
                "owner": {"login": "owner", "id": 1},
                "html_url": "https://github.com/owner/repo",
                "stargazers_count": 100,
                "forks_count": 10,
                "open_issues_count": 5,
                "created_at": "2020-01-01T00:00:00Z",
                "updated_at": "2024-01-01T00:00:00Z",
                "language": "Python",
            },
        )
    )

    repo = await github_client.get_repository("owner", "repo")
    assert repo.full_name == "owner/repo"
    assert repo.language == "Python"


async def test_get_repository_languages(
    github_api: respx.MockRouter, github_client: GitHubClient
) -> None:
    github_api.get("/repos/owner/repo/languages").mock(
        return_value=Response(200, json={"Python": 900, "Shell": 100})
    )

    languages = await github_client.get_repository_languages("owner", "repo")
    assert languages == {"Python": 90.0, "Shell": 10.0}


async def test_get_readme(github_api: respx.MockRouter, github_client: GitHubClient) -> None:
    import base64

    content = base64.b64encode(b"# Hello\nWorld").decode()
    github_api.get("/repos/owner/repo/readme").mock(
        return_value=Response(200, json={"content": content})
    )

    readme = await github_client.get_readme("owner", "repo")
    assert readme == "# Hello\nWorld"


async def test_get_readme_not_found(
    github_api: respx.MockRouter, github_client: GitHubClient
) -> None:
    github_api.get("/repos/owner/repo/readme").mock(return_value=Response(404))
    assert await github_client.get_readme("owner", "repo") == ""


async def test_rate_limit_headers(
    github_api: respx.MockRouter, github_client: GitHubClient
) -> None:
    github_api.get("/rate_limit").mock(
        return_value=Response(
            200,
            json={"resources": {"core": {"limit": 60, "remaining": 30, "reset": 1700000000}}},
            headers={"x-ratelimit-remaining": "30", "x-ratelimit-reset": "1700000000"},
        )
    )

    data = await github_client.get_rate_limit()
    assert data["resources"]["core"]["remaining"] == 30
    assert github_client._rate_limit_remaining == 30
