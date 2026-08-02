# MCP Open-Source Super Agent

<div align="center">

🚀 **A Python-based MCP super-agent that discovers, analyzes, plans, and deploys open-source projects to solve user problems automatically.**

[![CI](https://github.com/jankoli/mcp-server-github-trend/actions/workflows/ci.yml/badge.svg)](https://github.com/jankoli/mcp-server-github-trend/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![MCP](https://img.shields.io/badge/MCP-Model%20Context%20Protocol-orange)](https://modelcontextprotocol.io/)

English | [中文](./README.md)

</div>

---

## Overview

This project is a [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) server. It goes far beyond a simple GitHub trend viewer: it understands user intent, automatically discovers relevant open-source projects, analyzes repository health, generates deployment/integration plans, and can safely execute commands inside a sandbox.

### Core Capabilities

- **Intent Understanding**: Extract goals, constraints, preferred stack, and urgency from natural language
- **Multi-Source Discovery**: Search GitHub repositories, topics, users, and issues
- **Repository Intelligence**: Multi-dimensional health scoring, README summarization, stack detection, risk flags
- **Solution Planning**: Generate actionable deployment or integration plans
- **Safe Execution**: Run allow-listed commands inside a controlled working directory
- **Observability**: Structured logging, Prometheus metrics, optional FastAPI dashboard
- **Multi-Tier Cache**: Memory, disk, and Redis cache backends
- **Bilingual Output**: Switch between Chinese and English for all outputs

---

## Quick Start

### Installation

```bash
pip install -e ".[all]"
```

### Configuration

Create a `.env` file (optional; unauthenticated GitHub API calls are rate-limited):

```bash
OSS_AGENT_GITHUB_TOKEN=ghp_xxxxxxxx
```

### Use as an MCP Server

Configure it in Claude Desktop, Cursor, or any MCP-compatible client:

```json
{
  "mcpServers": {
    "github-trend": {
      "command": "mcp-oss-agent",
      "args": ["serve"],
      "env": {
        "OSS_AGENT_GITHUB_TOKEN": "ghp_xxxxxxxx"
      }
    }
  }
}
```

### CLI Usage

```bash
# Show help
mcp-oss-agent --help

# Search repositories
mcp-oss-agent search "python web framework" --language python --per-page 10

# Analyze a repository
mcp-oss-agent analyze jankoli mcp-server-github-trend

# Let the agent solve your problem
mcp-oss-agent solve "deploy a Python backend service" --output-lang en

# Launch the web dashboard
mcp-oss-agent web --host 127.0.0.1 --port 8080
```

---

## MCP Tools

| Tool Name | Description |
| --- | --- |
| `search_repositories` | Search GitHub repositories by keyword, language, or topic |
| `get_repository` | Fetch detailed metadata for a specific repository |
| `analyze_repository` | Deep health and risk analysis of a repository |
| `get_readme` | Fetch and decode a repository README |
| `get_trending_repositories` | Discover recently created popular repositories |
| `get_user_repositories` | List recent repositories for a user or organization |
| `search_issues` | Search GitHub issues and pull requests |
| `solve_problem` | Understand a user problem, find candidates, and generate a plan |
| `compare_repositories` | Compare multiple repositories by health and risk |
| `get_rate_limit` | Show current GitHub API rate limit status |

---

## Architecture

```mermaid
flowchart TB
    User[User Request]
    Intent[Intent Engine]
    Discovery[GitHub Discovery]
    Analyzer[Repository Analyzer]
    Planner[Solution Planner]
    Executor[Safe Executor]
    Cache[(Multi-Tier Cache)]
    Metrics[Metrics & Logs]

    User --> Intent
    Intent --> Discovery
    Discovery --> Cache
    Discovery --> Analyzer
    Analyzer --> Planner
    Planner --> Executor
    Executor --> Metrics
```

---

## Project Structure

```
src/mcp_server_github_trend/
├── __init__.py
├── __main__.py
├── server.py              # MCP server entry
├── cli.py                 # Typer CLI
├── web.py                 # FastAPI dashboard
├── config.py              # Pydantic settings
├── models.py              # Pydantic domain models
├── github_client.py       # Async GitHub REST client
├── analyzer.py            # Repository health analyzer
├── intent.py              # Intent understanding engine
├── planner.py             # Solution planner
├── executor.py            # Safe command executor
├── cache/                 # Memory / disk / Redis caches
└── utils/                 # Logging, retry, i18n
```

---

## Configuration

All settings can be overridden via environment variables with the `OSS_AGENT_` prefix:

| Environment Variable | Default | Description |
| --- | --- | --- |
| `OSS_AGENT_GITHUB_TOKEN` | - | GitHub Personal Access Token |
| `OSS_AGENT_CACHE_BACKEND` | `memory` | Cache backend: `memory` / `disk` / `redis` |
| `OSS_AGENT_CACHE_TTL` | `300` | Cache TTL in seconds |
| `OSS_AGENT_EXECUTION_ENABLED` | `0` | Whether to allow command execution |
| `OSS_AGENT_EXECUTION_ALLOWLIST` | `git,python,pip,npm,uv` | Allowed command prefixes |
| `OSS_AGENT_WEB_ENABLED` | `0` | Whether to enable the web dashboard |
| `OSS_AGENT_DEFAULT_LANGUAGE` | `zh` | Default output language: `zh` / `en` |

---

## Development

```bash
# Install development dependencies
pip install -e ".[dev]"

# Run tests
pytest tests/ -q

# Lint and type check
ruff check src tests
ruff format --check src tests
mypy src

# Build
python -m build
```

---

## License

[MIT](./LICENSE)
