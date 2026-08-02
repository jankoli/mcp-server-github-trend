"""MCP server implementation.

Exposes a rich set of tools for open-source intelligence and autonomous
problem solving via the Model Context Protocol.
"""

from __future__ import annotations

import asyncio
import json
from contextlib import asynccontextmanager
from typing import Any

import mcp_types as types
from mcp.server import Server
from mcp.server.stdio import stdio_server

from mcp_server_github_trend.analyzer import RepositoryAnalyzer
from mcp_server_github_trend.cache import create_cache
from mcp_server_github_trend.config import Settings, get_settings
from mcp_server_github_trend.executor import CommandExecutor
from mcp_server_github_trend.github_client import GitHubClient
from mcp_server_github_trend.intent import IntentEngine
from mcp_server_github_trend.models import AnalysisReport, Language
from mcp_server_github_trend.planner import SolutionPlanner
from mcp_server_github_trend.utils.i18n import t
from mcp_server_github_trend.utils.logging import configure_logging, get_logger

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Tool definitions
# ---------------------------------------------------------------------------

TOOLS: list[types.Tool] = [
    types.Tool(
        name="search_repositories",
        description="Search GitHub repositories by keywords, language, or topic.",
        input_schema={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query"},
                "language": {"type": "string", "description": "Programming language filter"},
                "sort": {
                    "type": "string",
                    "enum": ["stars", "forks", "updated"],
                    "default": "stars",
                },
                "per_page": {"type": "integer", "default": 10, "maximum": 100},
                "language_output": {"type": "string", "enum": ["zh", "en"], "default": "zh"},
            },
            "required": ["query"],
        },
    ),
    types.Tool(
        name="get_repository",
        description="Fetch detailed metadata for a specific GitHub repository.",
        input_schema={
            "type": "object",
            "properties": {
                "owner": {"type": "string"},
                "repo": {"type": "string"},
                "language_output": {"type": "string", "enum": ["zh", "en"], "default": "zh"},
            },
            "required": ["owner", "repo"],
        },
    ),
    types.Tool(
        name="analyze_repository",
        description="Perform a deep health and risk analysis of a repository.",
        input_schema={
            "type": "object",
            "properties": {
                "owner": {"type": "string"},
                "repo": {"type": "string"},
                "language_output": {"type": "string", "enum": ["zh", "en"], "default": "zh"},
            },
            "required": ["owner", "repo"],
        },
    ),
    types.Tool(
        name="get_readme",
        description="Fetch and decode the README of a GitHub repository.",
        input_schema={
            "type": "object",
            "properties": {
                "owner": {"type": "string"},
                "repo": {"type": "string"},
                "max_lines": {"type": "integer", "default": 100},
            },
            "required": ["owner", "repo"],
        },
    ),
    types.Tool(
        name="get_trending_repositories",
        description="Discover recently created popular repositories.",
        input_schema={
            "type": "object",
            "properties": {
                "language": {"type": "string"},
                "since": {
                    "type": "string",
                    "enum": ["daily", "weekly", "monthly"],
                    "default": "weekly",
                },
                "per_page": {"type": "integer", "default": 10},
                "language_output": {"type": "string", "enum": ["zh", "en"], "default": "zh"},
            },
        },
    ),
    types.Tool(
        name="get_user_repositories",
        description="List recent repositories for a GitHub user or organization.",
        input_schema={
            "type": "object",
            "properties": {
                "username": {"type": "string"},
                "limit": {"type": "integer", "default": 10},
                "language_output": {"type": "string", "enum": ["zh", "en"], "default": "zh"},
            },
            "required": ["username"],
        },
    ),
    types.Tool(
        name="search_issues",
        description="Search issues and pull requests across GitHub.",
        input_schema={
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "state": {"type": "string", "enum": ["open", "closed"], "default": "open"},
                "per_page": {"type": "integer", "default": 10},
            },
            "required": ["query"],
        },
    ),
    types.Tool(
        name="solve_problem",
        description="Understand a user problem, discover candidates, analyze, and generate a plan.",
        input_schema={
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "User's natural language problem description",
                },
                "language_output": {"type": "string", "enum": ["zh", "en"], "default": "zh"},
                "execute": {
                    "type": "boolean",
                    "default": False,
                    "description": "Whether to attempt safe execution of the plan",
                },
            },
            "required": ["query"],
        },
    ),
    types.Tool(
        name="compare_repositories",
        description="Compare multiple repositories by health score and risk.",
        input_schema={
            "type": "object",
            "properties": {
                "repositories": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of 'owner/repo' strings",
                },
                "language_output": {"type": "string", "enum": ["zh", "en"], "default": "zh"},
            },
            "required": ["repositories"],
        },
    ),
    types.Tool(
        name="get_rate_limit",
        description="Show current GitHub API rate limit status.",
        input_schema={"type": "object", "properties": {}},
    ),
]


# ---------------------------------------------------------------------------
# Server factory
# ---------------------------------------------------------------------------


class OSSAgentServer:
    """Encapsulates the MCP server and all tool handlers."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.cache = create_cache(
            settings.cache_backend,
            settings.cache_ttl,
            path=str(settings.cache_disk_path),
            url=settings.cache_redis_url,
        )
        self.github = GitHubClient(settings, cache=self.cache)
        self.analyzer = RepositoryAnalyzer(self.github)
        self.planner = SolutionPlanner()
        self.executor = CommandExecutor(settings)
        self.intent = IntentEngine(default_language=Language(settings.default_language))
        self.server = self._build_server()

    def _build_server(self) -> Server[dict[str, Any]]:
        @asynccontextmanager
        async def lifespan(server: Server[dict[str, Any]]) -> Any:
            yield {"agent": self}

        return Server(
            "mcp-server-github-trend",
            version="3.0.0",
            title="MCP Open-Source Super Agent",
            description="Autonomous open-source intelligence and deployment agent.",
            instructions=(
                "Use this server to discover, analyze, compare, and plan adoption of open-source "
                "projects. All tools support bilingual output via the language_output parameter."
            ),
            lifespan=lifespan,
            on_list_tools=self._on_list_tools,
            on_call_tool=self._on_call_tool,
        )

    async def _on_list_tools(
        self,
        ctx: Any,
        params: types.PaginatedRequestParams | None,
    ) -> types.ListToolsResult:
        return types.ListToolsResult(tools=TOOLS)

    async def _on_call_tool(
        self,
        ctx: Any,
        params: types.CallToolRequestParams,
    ) -> types.CallToolResult:
        name = params.name
        arguments = params.arguments or {}
        logger.info("tool_called", name=name, arguments=arguments)

        try:
            handler = getattr(self, f"_handle_{name}", None)
            if handler is None:
                return self._error(f"Unknown tool: {name}")
            result = await handler(arguments)
            return types.CallToolResult(content=[types.TextContent(text=result)])
        except Exception as exc:  # noqa: BLE001
            logger.exception("tool_error", name=name, error=str(exc))
            return self._error(f"Error executing {name}: {exc}")

    @staticmethod
    def _error(message: str) -> types.CallToolResult:
        return types.CallToolResult(
            content=[types.TextContent(text=json.dumps({"error": message}, ensure_ascii=False))],
            is_error=True,
        )

    # -----------------------------------------------------------------------
    # Tool handlers
    # -----------------------------------------------------------------------

    async def _handle_search_repositories(self, args: dict[str, Any]) -> str:
        result = await self.github.search_repositories(
            query=args["query"],
            language=args.get("language"),
            sort=args.get("sort", "stars"),
            per_page=args.get("per_page", 10),
        )
        lang = Language(args.get("language_output", self.settings.default_language))
        return self._format_search_result(result, lang)

    async def _handle_get_repository(self, args: dict[str, Any]) -> str:
        repo = await self.github.get_repository(args["owner"], args["repo"])
        lang = Language(args.get("language_output", self.settings.default_language))
        return self._format_repository(repo, lang)

    async def _handle_analyze_repository(self, args: dict[str, Any]) -> str:
        report = await self.analyzer.analyze(args["owner"], args["repo"])
        lang = Language(args.get("language_output", self.settings.default_language))
        return self._format_analysis(report, lang)

    async def _handle_get_readme(self, args: dict[str, Any]) -> str:
        readme = await self.github.get_readme(args["owner"], args["repo"])
        max_lines = args.get("max_lines", 100)
        lines = readme.splitlines()[:max_lines]
        return "\n".join(lines)

    async def _handle_get_trending_repositories(self, args: dict[str, Any]) -> str:
        result = await self.github.get_trending_repositories(
            language=args.get("language"),
            since=args.get("since", "weekly"),
            per_page=args.get("per_page", 10),
        )
        lang = Language(args.get("language_output", self.settings.default_language))
        return self._format_search_result(result, lang, title=t("trending_report", lang))

    async def _handle_get_user_repositories(self, args: dict[str, Any]) -> str:
        repos = await self.github.get_user_repositories(args["username"], args.get("limit", 10))
        return json.dumps(
            {
                "total": len(repos),
                "repositories": [
                    {
                        "full_name": r.full_name,
                        "description": r.description,
                        "stars": r.stargazers_count,
                        "language": r.language,
                    }
                    for r in repos
                ],
            },
            ensure_ascii=False,
            indent=2,
            default=str,
        )

    async def _handle_search_issues(self, args: dict[str, Any]) -> str:
        result = await self.github.search_issues(
            query=args["query"],
            state=args.get("state", "open"),
            per_page=args.get("per_page", 10),
        )
        return json.dumps(
            {
                "total_count": result.total_count,
                "issues": [
                    {
                        "number": i.number,
                        "title": i.title,
                        "state": i.state,
                        "url": i.html_url,
                    }
                    for i in result.items
                ],
            },
            ensure_ascii=False,
            indent=2,
            default=str,
        )

    async def _handle_solve_problem(self, args: dict[str, Any]) -> str:
        lang = Language(args.get("language_output", self.settings.default_language))
        problem = self.intent.parse(args["query"], language=lang)

        # Build a search query from the problem statement.
        query_parts = problem.goals + problem.preferred_stack
        search_query = " ".join(query_parts) or problem.original_query

        search_result = await self.github.search_repositories(
            query=search_query,
            language=problem.preferred_stack[0] if problem.preferred_stack else None,
            per_page=5,
        )

        # Analyze top candidates.
        candidates: list[AnalysisReport] = []
        for repo in search_result.items[:3]:
            try:
                owner, repo_name = repo.full_name.split("/")
                report = await self.analyzer.analyze(owner, repo_name)
                candidates.append(report)
            except Exception as exc:  # noqa: BLE001
                logger.warning("candidate_analysis_failed", repo=repo.full_name, error=str(exc))

        if not candidates:
            return json.dumps(
                {"error": "No suitable repositories found.", "intent": problem.model_dump()},
                ensure_ascii=False,
                indent=2,
                default=str,
            )

        plan = self.planner.plan(problem, candidates)

        execution_results = []
        if args.get("execute"):
            execution_results = await self.executor.execute_plan(plan)

        return json.dumps(
            {
                "intent": problem.model_dump(),
                "candidates": [self._analysis_summary(r) for r in candidates],
                "plan": plan.model_dump(),
                "execution_results": [er.model_dump() for er in execution_results],
            },
            ensure_ascii=False,
            indent=2,
            default=str,
        )

    async def _handle_compare_repositories(self, args: dict[str, Any]) -> str:
        reports: list[AnalysisReport] = []
        for full_name in args["repositories"]:
            owner, repo = full_name.split("/", 1)
            try:
                reports.append(await self.analyzer.analyze(owner, repo))
            except Exception as exc:  # noqa: BLE001
                logger.warning("compare_analysis_failed", repo=full_name, error=str(exc))
        lang = Language(args.get("language_output", self.settings.default_language))
        comparison = RepositoryAnalyzer.compare(reports, language=lang.value)
        return json.dumps(comparison, ensure_ascii=False, indent=2, default=str)

    async def _handle_get_rate_limit(self, args: dict[str, Any]) -> str:
        data = await self.github.get_rate_limit()
        return json.dumps(data, ensure_ascii=False, indent=2, default=str)

    # -----------------------------------------------------------------------
    # Formatters
    # -----------------------------------------------------------------------

    def _format_search_result(
        self,
        result: Any,
        lang: Language,
        title: str | None = None,
    ) -> str:
        lines: list[str] = []
        header = title or t("trending_report", lang)
        lines.append(f"# {header} ({result.total_count} total)")
        for repo in result.items:
            lines.append("")
            lines.append(f"## {repo.full_name}")
            lines.append(f"- {t('stars', lang)}: {repo.stargazers_count:,}")
            lines.append(f"- {t('forks', lang)}: {repo.forks_count:,}")
            lines.append(f"- {t('language', lang)}: {repo.language or 'N/A'}")
            lines.append(
                f"- {t('license', lang)}: {(repo.license.spdx_id if repo.license else 'N/A')}"
            )
            lines.append(f"- URL: {repo.html_url}")
            if repo.description:
                lines.append(f"- Description: {repo.description}")
        return "\n".join(lines)

    def _format_repository(self, repo: Any, lang: Language) -> str:
        return json.dumps(
            {
                "full_name": repo.full_name,
                "description": repo.description,
                "stars": repo.stargazers_count,
                "forks": repo.forks_count,
                "issues": repo.open_issues_count,
                "language": repo.language,
                "license": repo.license.spdx_id if repo.license else None,
                "created": repo.created_at.isoformat(),
                "updated": repo.updated_at.isoformat(),
                "url": str(repo.html_url),
            },
            ensure_ascii=False,
            indent=2,
            default=str,
        )

    def _format_analysis(self, report: AnalysisReport, lang: Language) -> str:
        h = report.health
        return json.dumps(
            {
                "repository": {
                    "full_name": report.repository.full_name,
                    "url": str(report.repository.html_url),
                    "description": report.repository.description,
                    "stars": report.repository.stargazers_count,
                    "language": report.repository.language,
                },
                "health": {
                    t("health_score", lang): h.score,
                    t("grade", lang): h.grade,
                    t("popularity", lang): h.dimensions.popularity,
                    t("maintenance", lang): h.dimensions.maintenance,
                    t("community", lang): h.dimensions.community,
                    t("quality", lang): h.dimensions.quality,
                    t("documentation", lang): h.dimensions.documentation,
                    "summary": h.summary,
                    "warnings": h.warnings,
                },
                "languages": report.languages,
                "stack": report.detected_stack,
                "setup_complexity": report.setup_complexity,
                "risk_flags": report.risk_flags,
                "readme_summary": report.readme_summary,
            },
            ensure_ascii=False,
            indent=2,
            default=str,
        )

    def _analysis_summary(self, report: AnalysisReport) -> dict[str, Any]:
        return {
            "full_name": report.repository.full_name,
            "score": report.health.score,
            "grade": report.health.grade,
            "setup_complexity": report.setup_complexity,
            "risk_flags": report.risk_flags,
        }

    # -----------------------------------------------------------------------
    # Entry point
    # -----------------------------------------------------------------------

    async def run(self) -> None:
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                self.server.create_initialization_options(),
            )


def main() -> None:
    """CLI entry point for the MCP server."""
    configure_logging()
    settings = get_settings()
    agent = OSSAgentServer(settings)
    asyncio.run(agent.run())
