"""Async GitHub API client with caching, retry, and rate-limit awareness."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any, cast

import httpx
from pydantic import TypeAdapter

from mcp_server_github_trend.cache.base import CacheBackend
from mcp_server_github_trend.config import Settings
from mcp_server_github_trend.models import (
    Contributor,
    Issue,
    Release,
    Repository,
    SearchResult,
)
from mcp_server_github_trend.utils.logging import get_logger
from mcp_server_github_trend.utils.retry import retry

logger = get_logger(__name__)


class GitHubClient:
    """Production-grade async GitHub REST client."""

    def __init__(self, settings: Settings, cache: CacheBackend | None = None) -> None:
        self.settings = settings
        self.cache = cache
        self._client: httpx.AsyncClient | None = None
        self._rate_limit_remaining: int | None = None
        self._rate_limit_reset: datetime | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            headers: dict[str, str] = {
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "mcp-oss-agent/3.0.0",
            }
            if self.settings.github_token:
                headers["Authorization"] = f"Bearer {self.settings.github_token}"
            self._client = httpx.AsyncClient(
                base_url=self.settings.github_api_base_url,
                headers=headers,
                timeout=self.settings.github_request_timeout,
                http2=True,
            )
        return self._client

    def _cache_key(self, *parts: str) -> str:
        return "github:" + ":".join(parts)

    async def _cached_request(
        self, key_parts: tuple[str, ...], path: str, params: Mapping[str, Any] | None = None
    ) -> Any:
        key = self._cache_key(*key_parts)
        if self.cache:
            cached = await self.cache.get(key)
            if cached is not None:
                logger.debug("cache_hit", key=key)
                return cached

        response = await self._request("GET", path, params=params)
        data = response.json()

        if self.cache:
            await self.cache.set(key, data)
        return data

    @retry()
    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: Mapping[str, Any] | None = None,
        json: Mapping[str, Any] | None = None,
    ) -> httpx.Response:
        client = await self._get_client()
        response = await client.request(method, path, params=params, json=json)

        self._rate_limit_remaining = int(response.headers.get("x-ratelimit-remaining", 0))
        reset_ts = response.headers.get("x-ratelimit-reset")
        if reset_ts:
            self._rate_limit_reset = datetime.fromtimestamp(int(reset_ts), tz=UTC)

        if response.status_code == 403 and self._rate_limit_remaining == 0:
            logger.warning("github_rate_limit_exceeded", reset=self._rate_limit_reset)

        response.raise_for_status()
        return response

    async def search_repositories(
        self,
        query: str,
        *,
        language: str | None = None,
        sort: str = "stars",
        order: str = "desc",
        per_page: int = 30,
        page: int = 1,
    ) -> SearchResult:
        """Search GitHub repositories."""
        q = query
        if language:
            q += f" language:{language}"
        params = {"q": q, "sort": sort, "order": order, "per_page": per_page, "page": page}
        data = await self._cached_request(
            ("search", "repos", q, str(page)), "/search/repositories", params
        )

        repos = TypeAdapter(list[Repository]).validate_python(data.get("items", []))
        return SearchResult(total_count=data.get("total_count", 0), items=repos)

    async def get_repository(self, owner: str, repo: str) -> Repository:
        """Fetch repository metadata."""
        data = await self._cached_request(("repo", owner, repo), f"/repos/{owner}/{repo}")
        return Repository.model_validate(data)

    async def get_repository_languages(self, owner: str, repo: str) -> dict[str, float]:
        """Return language byte distribution as percentages."""
        data = await self._cached_request(
            ("languages", owner, repo), f"/repos/{owner}/{repo}/languages"
        )
        total = sum(data.values()) if data else 0
        if total == 0:
            return {}
        return {lang: round((bytes_count / total) * 100, 2) for lang, bytes_count in data.items()}

    async def get_repository_contributors(
        self, owner: str, repo: str, limit: int = 30
    ) -> list[Contributor]:
        """Fetch top contributors."""
        params = {"per_page": limit}
        data = await self._cached_request(
            ("contributors", owner, repo), f"/repos/{owner}/{repo}/contributors", params
        )
        contributors = TypeAdapter(list[Contributor]).validate_python(data)
        return contributors[:limit]

    async def get_repository_releases(
        self, owner: str, repo: str, limit: int = 10
    ) -> list[Release]:
        """Fetch recent releases."""
        params = {"per_page": limit}
        data = await self._cached_request(
            ("releases", owner, repo), f"/repos/{owner}/{repo}/releases", params
        )
        releases = []
        for item in data:
            release = Release(
                id=item["id"],
                tag_name=item["tag_name"],
                name=item.get("name"),
                body=item.get("body"),
                html_url=item["html_url"],
                published_at=item.get("published_at"),
                draft=item.get("draft", False),
                prerelease=item.get("prerelease", False),
                author_login=item.get("author", {}).get("login"),
            )
            releases.append(release)
        return releases

    async def get_readme(self, owner: str, repo: str) -> str:
        """Fetch README raw content."""
        client = await self._get_client()
        response = await client.get(f"/repos/{owner}/{repo}/readme")
        if response.status_code == 404:
            return ""
        response.raise_for_status()
        import base64

        content = response.json().get("content", "")
        return base64.b64decode(content).decode("utf-8", errors="replace")

    async def search_issues(
        self,
        query: str,
        *,
        state: str = "open",
        sort: str = "updated",
        order: str = "desc",
        per_page: int = 30,
        page: int = 1,
    ) -> SearchResult:
        """Search issues and pull requests."""
        params = {"q": query, "sort": sort, "order": order, "per_page": per_page, "page": page}
        data = await self._cached_request(
            ("search", "issues", query, str(page)), "/search/issues", params
        )

        issues = []
        for item in data.get("items", []):
            issues.append(
                Issue(
                    id=item["id"],
                    number=item["number"],
                    title=item["title"],
                    state=item["state"],
                    html_url=item["html_url"],
                    user_login=item.get("user", {}).get("login"),
                    created_at=item["created_at"],
                    updated_at=item["updated_at"],
                    comments=item.get("comments", 0),
                    body=item.get("body"),
                    labels=[label["name"] for label in item.get("labels", [])],
                )
            )
        return SearchResult(total_count=data.get("total_count", 0), items=issues)

    async def get_user_repositories(self, username: str, limit: int = 30) -> list[Repository]:
        """Fetch recent repositories for a user or org."""
        params = {"sort": "updated", "direction": "desc", "per_page": limit}
        data = await self._cached_request(
            ("user_repos", username), f"/users/{username}/repos", params
        )
        return TypeAdapter(list[Repository]).validate_python(data)

    async def get_user_profile(self, username: str) -> dict[str, Any]:
        """Fetch user profile."""
        return cast(
            dict[str, Any], await self._cached_request(("user", username), f"/users/{username}")
        )

    async def get_rate_limit(self) -> dict[str, Any]:
        """Fetch current rate limit status."""
        data = await self._request("GET", "/rate_limit")
        return cast(dict[str, Any], data.json())

    async def get_trending_repositories(
        self,
        *,
        language: str | None = None,
        since: str = "weekly",
        per_page: int = 30,
    ) -> SearchResult:
        """Find recently created popular repositories."""
        date_map = {"daily": 1, "weekly": 7, "monthly": 30}
        days = date_map.get(since, 7)
        from datetime import timedelta

        from_date = (datetime.now(tz=UTC) - timedelta(days=days)).strftime("%Y-%m-%d")
        q = f"created:>{from_date}"
        if language:
            q += f" language:{language}"
        params = {"q": q, "sort": "stars", "order": "desc", "per_page": per_page}
        data = await self._cached_request(
            ("trending", since, language or "all", str(per_page)), "/search/repositories", params
        )
        repos = TypeAdapter(list[Repository]).validate_python(data.get("items", []))
        return SearchResult(total_count=data.get("total_count", 0), items=repos)

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    async def __aenter__(self) -> GitHubClient:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.close()
