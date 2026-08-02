"""Typer-based command line interface."""

from __future__ import annotations

import asyncio
import json
from typing import Any

import typer
from rich.console import Console
from rich.json import JSON
from rich.table import Table
from rich.tree import Tree

from mcp_server_github_trend.analyzer import RepositoryAnalyzer
from mcp_server_github_trend.cache import create_cache
from mcp_server_github_trend.config import Settings, get_settings, set_settings
from mcp_server_github_trend.github_client import GitHubClient
from mcp_server_github_trend.intent import IntentEngine
from mcp_server_github_trend.models import Language
from mcp_server_github_trend.planner import SolutionPlanner
from mcp_server_github_trend.server import main as server_main
from mcp_server_github_trend.utils.i18n import t
from mcp_server_github_trend.utils.logging import configure_logging, get_logger
from mcp_server_github_trend.web import create_web_app

app = typer.Typer(
    name="mcp-oss-agent",
    help="MCP Open-Source Super Agent CLI",
    no_args_is_help=True,
    rich_markup_mode="rich",
)
console = Console()
logger = get_logger(__name__)


def _load_settings(
    github_token: str | None,
    cache_backend: str | None,
    language: str | None,
    execution_enabled: bool | None,
) -> Settings:
    """Load settings with optional CLI overrides."""
    overrides: dict[str, Any] = {}
    if github_token:
        overrides["github_token"] = github_token
    if cache_backend:
        overrides["cache_backend"] = cache_backend
    if language:
        overrides["default_language"] = language
    if execution_enabled is not None:
        overrides["execution_enabled"] = execution_enabled

    if overrides:
        set_settings(Settings(**overrides))
    configure_logging()
    return get_settings()


@app.command(name="serve")
def serve() -> None:
    """Run the MCP server over stdio."""
    server_main()


@app.command(name="search")
def search(
    query: str = typer.Argument(..., help="Search query"),
    language: str | None = typer.Option(
        None, "--language", "-l", help="Programming language filter"
    ),
    per_page: int = typer.Option(10, "--per-page", "-n", help="Number of results"),
    output_language: str = typer.Option("zh", "--output-lang", help="Output language: zh or en"),
    github_token: str | None = typer.Option(
        None, "--github-token", envvar="OSS_AGENT_GITHUB_TOKEN"
    ),
    cache_backend: str | None = typer.Option(
        "memory", "--cache", help="Cache backend: memory, disk, redis"
    ),
) -> None:
    """Search GitHub repositories."""
    settings = _load_settings(github_token, cache_backend, output_language, None)

    async def _run() -> None:
        cache = create_cache(
            settings.cache_backend,
            settings.cache_ttl,
            path=str(settings.cache_disk_path),
            url=settings.cache_redis_url,
        )
        async with GitHubClient(settings, cache=cache) as gh:
            result = await gh.search_repositories(query, language=language, per_page=per_page)
            lang = Language(output_language)
            table = Table(title=f"{t('trending_report', lang)}: {query}")
            table.add_column(t("language", lang))
            table.add_column("Repo")
            table.add_column(t("stars", lang), justify="right")
            table.add_column(t("forks", lang), justify="right")
            table.add_column("Description")
            for repo in result.items:
                table.add_row(
                    repo.language or "-",
                    repo.full_name,
                    f"{repo.stargazers_count:,}",
                    f"{repo.forks_count:,}",
                    (repo.description or "")[:60],
                )
            console.print(table)

    asyncio.run(_run())


@app.command(name="analyze")
def analyze(
    owner: str = typer.Argument(..., help="Repository owner"),
    repo: str = typer.Argument(..., help="Repository name"),
    output_language: str = typer.Option("zh", "--output-lang", help="Output language: zh or en"),
    github_token: str | None = typer.Option(
        None, "--github-token", envvar="OSS_AGENT_GITHUB_TOKEN"
    ),
    cache_backend: str | None = typer.Option("memory", "--cache", help="Cache backend"),
) -> None:
    """Analyze a GitHub repository."""
    settings = _load_settings(github_token, cache_backend, output_language, None)

    async def _run() -> None:
        cache = create_cache(
            settings.cache_backend,
            settings.cache_ttl,
            path=str(settings.cache_disk_path),
            url=settings.cache_redis_url,
        )
        async with GitHubClient(settings, cache=cache) as gh:
            analyzer = RepositoryAnalyzer(gh)
            report = await analyzer.analyze(owner, repo)
            h = report.health
            lang = Language(output_language)

            tree = Tree(f"[bold]{report.repository.full_name}[/bold]")
            tree.add(f"{t('health_score', lang)}: {h.score} ({h.grade})")
            tree.add(f"{t('stars', lang)}: {report.repository.stargazers_count:,}")
            tree.add(f"{t('language', lang)}: {report.repository.language or 'N/A'}")
            tree.add(
                f"{t('license', lang)}: {(report.repository.license.spdx_id if report.repository.license else 'N/A')}"
            )
            tree.add(f"Setup: {report.setup_complexity}")
            if report.risk_flags:
                tree.add(f"Risk flags: {', '.join(report.risk_flags)}")
            if h.warnings:
                warnings = tree.add("Warnings")
                for w in h.warnings:
                    warnings.add(f"[red]{w}[/red]")
            console.print(tree)

    asyncio.run(_run())


@app.command(name="solve")
def solve(
    query: str = typer.Argument(..., help="Your problem description"),
    output_language: str = typer.Option("zh", "--output-lang", help="Output language: zh or en"),
    execute: bool = typer.Option(
        False, "--execute", help="Attempt safe execution of generated plan"
    ),
    github_token: str | None = typer.Option(
        None, "--github-token", envvar="OSS_AGENT_GITHUB_TOKEN"
    ),
    cache_backend: str | None = typer.Option("memory", "--cache", help="Cache backend"),
) -> None:
    """Understand a problem and generate an adoption plan."""
    settings = _load_settings(github_token, cache_backend, output_language, execute)

    async def _run() -> None:
        cache = create_cache(
            settings.cache_backend,
            settings.cache_ttl,
            path=str(settings.cache_disk_path),
            url=settings.cache_redis_url,
        )
        async with GitHubClient(settings, cache=cache) as gh:
            intent = IntentEngine(default_language=Language(output_language))
            analyzer = RepositoryAnalyzer(gh)
            planner = SolutionPlanner()

            problem = intent.parse(query)
            console.print(f"[bold]Detected intent:[/bold] {problem.goals}")

            search_query = " ".join(problem.goals + problem.preferred_stack) or query
            result = await gh.search_repositories(
                query=search_query,
                language=problem.preferred_stack[0] if problem.preferred_stack else None,
                per_page=5,
            )

            candidates = []
            for repo in result.items[:3]:
                try:
                    owner, repo_name = repo.full_name.split("/")
                    report = await analyzer.analyze(owner, repo_name)
                    candidates.append(report)
                except Exception as exc:  # noqa: BLE001
                    logger.warning("candidate_analysis_failed", repo=repo.full_name, error=str(exc))

            if not candidates:
                console.print("[red]No suitable repositories found.[/red]")
                raise typer.Exit(1)

            plan = planner.plan(problem, candidates)
            console.print(JSON(json.dumps(plan.model_dump(), ensure_ascii=False, default=str)))

    asyncio.run(_run())


@app.command(name="web")
def web(
    host: str = typer.Option("127.0.0.1", "--host"),
    port: int = typer.Option(8080, "--port"),
    github_token: str | None = typer.Option(
        None, "--github-token", envvar="OSS_AGENT_GITHUB_TOKEN"
    ),
) -> None:
    """Launch the FastAPI monitoring dashboard."""
    settings = _load_settings(github_token, None, None, None)
    app = create_web_app(settings)
    import uvicorn

    uvicorn.run(app, host=host, port=port)


@app.command(name="config")
def show_config() -> None:
    """Display effective configuration."""
    settings = get_settings()
    console.print(JSON(json.dumps(settings.model_dump(), ensure_ascii=False, default=str)))
