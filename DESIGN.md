# MCP Open-Source Super Agent — Design Document

## Vision

Transform `mcp-server-github-trend` from a simple GitHub trend viewer into an
**autonomous open-source intelligence agent**. The agent receives a natural-language
problem, discovers relevant open-source projects / MCP servers / skills on GitHub,
analyzes them, and produces an actionable deployment or integration plan that can
be executed automatically.

## Core Capabilities

1. **Intent Understanding**
   - Parse user request into goals, constraints, preferred language/stack, urgency.
   - Output a structured `ProblemStatement`.

2. **Multi-Source Discovery**
   - Search GitHub repositories, topics, users, issues.
   - Search for MCP servers by keyword / topic.
   - Search for installable skills / packages (npm, pypi, etc.).

3. **Repository Intelligence**
   - Health scoring (popularity, maintenance, quality, docs).
   - README extraction and summarization.
   - Language / dependency / topic analysis.
   - Contributor and release analysis.

4. **Solution Planning**
   - Rank candidates by relevance to the problem.
   - Generate a step-by-step integration or deployment plan.
   - Estimate risk and required effort.

5. **Execution & Verification**
   - Clone repositories, install dependencies, run commands.
   - Verify results (exit codes, output matching, smoke tests).
   - Report success / failure with logs.

6. **Observability**
   - Structured logging, metrics (Prometheus), optional web dashboard.
   - Multi-level cache (memory / disk / Redis).
   - Plugin registry for extending discovery and analysis sources.

## Architecture

```mermaid
flowchart TB
    User[User Query]
    Intent[Intent Engine]
    Discovery{Discovery Hub}
    GH[GitHub Source]
    NPM[NPM / PyPI Source]
    Local[Local Skill Registry]
    Analyzer[Analyzer Engine]
    Planner[Solution Planner]
    Executor[Command Executor]
    Verifier[Result Verifier]
    Cache[(Multi-Tier Cache)]
    Metrics[Metrics / Logs]

    User --> Intent
    Intent --> Discovery
    Discovery --> GH
    Discovery --> NPM
    Discovery --> Local
    GH --> Cache
    NPM --> Cache
    Local --> Cache
    Discovery --> Analyzer
    Analyzer --> Planner
    Planner --> Executor
    Executor --> Verifier
    Verifier --> Metrics
```

## Module Structure

```
src/mcp_server_github_trend/
├── __init__.py
├── __main__.py
├── server.py              # FastMCP server entry
├── agent.py               # Orchestrator: intent -> discovery -> plan -> execute
├── cli.py                 # Typer CLI
├── config.py              # Pydantic settings
├── models.py              # Pydantic domain models
├── github_client.py       # Async GitHub REST client
├── package_clients.py     # NPM / PyPI clients
├── analytics.py           # Scoring & ranking
├── intent.py              # Intent extraction engine
├── planner.py             # Solution plan generator
├── executor.py            # Safe command executor
├── verifier.py            # Result verification
├── cache/                 # Memory / disk / Redis caches
├── formatters/            # Output formatters (multi-language)
├── plugins/               # Plugin registry & base classes
├── tools/                 # MCP tool definitions
├── web/                   # Optional FastAPI dashboard
└── utils/                 # Retry, logging, i18n
```

## Tools (MCP)

| Tool | Purpose |
|------|---------|
| `understand_problem` | Turn a user request into a structured problem statement. |
| `discover_solutions` | Search and rank projects / MCPs / skills for a problem. |
| `analyze_repository` | Deep analysis of a repo: health, README summary, stack. |
| `compare_solutions` | Compare multiple candidates side-by-side. |
| `generate_plan` | Produce a deployment/integration plan. |
| `execute_plan` | Execute plan steps safely and report results. |
| `verify_solution` | Run verification checks against an installed project. |
| `search_repositories` | Raw GitHub repository search. |
| `get_repository` | Repository metadata. |
| `get_readme` | README content. |
| `get_trending` | Trending repositories. |
| `get_health` | Repository health score. |
| `get_rate_limit` | GitHub API quota. |

## README Languages

- `README.md` — Chinese (default)
- `README.en.md` — English
- Top banner with links to switch language.

## Tech Stack

- Python 3.11+
- `mcp` (FastMCP) — official Python SDK
- `httpx` — async HTTP
- `pydantic-settings` — configuration
- `typer` — CLI
- `structlog` — logging
- `pytest` + `pytest-asyncio` — tests
- `prometheus-client` — metrics
- `fastapi` / `uvicorn` — optional dashboard
- `diskcache` / `redis` — optional persistent cache
