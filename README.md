<div align="center">

<pre>
  ███╗   ███╗  ██████╗██████╗     ███████╗███████╗██████╗ ██╗   ██╗███████╗██████╗
  ████╗ ████║ ██╔════╝██╔══██╗    ██╔════╝██╔════╝██╔══██╗██║   ██║██╔════╝██╔══██╗
  ██╔████╔██║ ██║     ██████╔╝    ███████╗█████╗  ██████╔╝██║   ██║█████╗  ██║  ██║
  ██║╚██╔╝██║ ██║     ██╔═══╝     ╚════██║██╔══╝  ██╔══██╗╚██╗ ██╔╝██╔══╝  ██║  ██║
  ██║ ╚═╝ ██║ ╚██████╗██║         ███████║███████╗██║  ██║ ╚████╔╝ ███████╗██████╔╝
  ╚═╝     ╚═╝  ╚═════╝╚═╝         ╚══════╝╚══════╝╚═╝  ╚═╝  ╚═══╝  ╚══════╝╚═════╝

      GitHub Open-Source Intelligence for AI Assistants and Terminals
</pre>

**Production-grade MCP server, CLI, and analytics toolkit for discovering and evaluating GitHub repositories.**

Discover trends, score repository health, compare projects, and surface actionable open-source intelligence — without leaving your editor or terminal.

[![CI](https://github.com/jankoli/mcp-server-github-trend/actions/workflows/ci.yml/badge.svg)](https://github.com/jankoli/mcp-server-github-trend/actions/workflows/ci.yml)
[![Release](https://github.com/jankoli/mcp-server-github-trend/actions/workflows/release.yml/badge.svg)](https://github.com/jankoli/mcp-server-github-trend/actions/workflows/release.yml)
[![npm version](https://img.shields.io/npm/v/mcp-server-github-trend.svg)](https://www.npmjs.com/package/mcp-server-github-trend)
[![Node.js >= 18](https://img.shields.io/badge/node-%3E%3D18.0.0-blue)](https://nodejs.org/)
[![Docker](https://img.shields.io/badge/docker-supported-blue)](https://hub.docker.com/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Coverage](https://img.shields.io/badge/coverage-27%20tests-blue)](tests/)

</div>

---

## Table of Contents

- [Why this project](#why-this-project)
- [What it does](#what-it-does)
- [Real-world use cases](#real-world-use-cases)
- [Architecture](#architecture)
- [Quick start](#quick-start)
- [MCP client configuration](#mcp-client-configuration)
- [CLI reference](#cli-reference)
- [Tool matrix](#tool-matrix)
- [Reliability and performance](#reliability-and-performance)
- [Security](#security)
- [Environment variables](#environment-variables)
- [Docker](#docker)
- [Development](#development)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)

---

## Why this project

GitHub retired its native Trending page in 2022, but the demand for high-quality open-source intelligence has only grown. Engineers, researchers, and product teams still need to answer questions like:

- Which repositories are gaining momentum in a specific language or ecosystem?
- How healthy is a dependency before we adopt it?
- Who are the active maintainers, and how responsive is the community?
- What are the most relevant issues, releases, or discussion topics right now?
- How does one library compare to another across popularity, maintenance, and quality?

Existing solutions tend to fall into two camps: static lists that go stale quickly, or raw API clients that require you to write glue code for every query. This project sits in the middle — a structured, reusable layer that turns GitHub data into answers you can act on.

---

## What it does

- **15 MCP tools** for repositories, users, issues, releases, languages, contributors, rate limits, health scoring, comparison, and aggregated trending reports.
- **Standalone CLI** for scripts, CI pipelines, and quick terminal lookups.
- **Repository health scoring** that combines popularity, maintenance, community, quality, and documentation signals into a single 0-100 score with a grade.
- **Side-by-side repository comparison** with composite ranking and dimension breakdowns.
- **Trending aggregation** that surfaces language distribution, topic clusters, and momentum signals from recently created popular repositories.
- **Smart caching and retry logic** to stay within GitHub rate limits while keeping responses fast.
- **Docker support** for containerized, self-hosted, or ephemeral deployments.
- **Zero-config defaults** with full override through environment variables.

---

## Real-world use cases

| Scenario | What to ask or run |
|----------|-------------------|
| Evaluate a dependency before adoption | `health owner/repo` or "Score the health of facebook/react" |
| Find rising projects in an ecosystem | `trend --language rust --since weekly --limit 20` |
| Compare competing libraries | `compare reduxjs/redux pmndrs/zustand` |
| Identify good first issues | `search "good first issue" --language python --state open` |
| Research a maintainer | `user username` or "What has this user open-sourced recently?" |
| Track release activity | `releases owner/repo` |
| Monitor API quota | `rate-limit` |

---

## Architecture

```mermaid
flowchart TB
    subgraph Clients
        A[Claude / Cursor / VS Code / TRAE]
        B[Terminal CLI]
        C[CI pipeline or cron job]
    end

    subgraph Server["mcp-server-github-trend"]
        D[Tool Registry<br/>15 typed MCP tools]
        E[Analytics Engine]
        F[CLI Parser]
        G[GitHub Client]
        H[In-Memory TTL Cache]
        I[Structured Logger]
        J[Config Loader]
    end

    K[GitHub REST API]

    A -->|stdio| D
    B -->|argv| F
    C -->|argv| F
    D --> E
    D --> G
    F --> G
    G --> H
    G --> I
    G --> J
    G -->|HTTPS| K
```

Design principles:

- **Tool-first**: every capability is a strongly-typed Zod schema plus a focused handler, which makes extending the server straightforward.
- **Resilient**: exponential backoff for transient errors, AbortController timeouts, and configurable retry limits.
- **Efficient**: TTL cache reduces repeated API calls; cache keys are scoped by endpoint and parameters so data stays fresh without over-fetching.
- **Observable**: structured JSON logs to stderr, with levels from silent to debug.
- **Portable**: runs as a single Node.js binary, a Docker image, or an `npx` invocation.

---

## Quick start

### MCP server via npx

```bash
npx -y mcp-server-github-trend
```

### CLI via npx

```bash
# Search repositories
npx -y mcp-server-github-trend search "mcp server" --language typescript --limit 5

# Repository health analysis
npx -y mcp-server-github-trend health modelcontextprotocol/servers

# Trending report
npx -y mcp-server-github-trend trend --language python --since weekly

# Compare projects
npx -y mcp-server-github-trend compare facebook/react vuejs/vue angular/angular
```

### Local development

```bash
git clone https://github.com/jankoli/mcp-server-github-trend.git
cd mcp-server-github-trend
npm install
npm run build
npm start                  # MCP server
node dist/index.js --help  # CLI help
```

---

## MCP client configuration

### Claude Desktop

Edit `~/Library/Application Support/Claude/claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "github-trend": {
      "command": "npx",
      "args": ["-y", "mcp-server-github-trend"],
      "env": {
        "GITHUB_TOKEN": "ghp_xxxxxxxxxxxx"
      }
    }
  }
}
```

### VS Code

Add to `.vscode/mcp.json`:

```json
{
  "mcp": {
    "servers": {
      "github-trend": {
        "command": "npx",
        "args": ["-y", "mcp-server-github-trend"],
        "env": {
          "GITHUB_TOKEN": "ghp_xxxxxxxxxxxx"
        }
      }
    }
  }
}
```

### Cursor

In Cursor settings under MCP, add:

```json
{
  "mcpServers": {
    "github-trend": {
      "command": "npx",
      "args": ["-y", "mcp-server-github-trend"],
      "env": {
        "GITHUB_TOKEN": "ghp_xxxxxxxxxxxx"
      }
    }
  }
}
```

### TRAE

Add a new MCP server with command:

```bash
npx -y mcp-server-github-trend
```

and set `GITHUB_TOKEN` in the environment variables panel.

---

## CLI reference

```text
Usage:
  mcp-server-github-trend <command> [options]

Commands:
  search <query>              Search repositories
  repo <owner/repo>           Get repository metadata
  readme <owner/repo>         Fetch README content
  trend [--since]             Trending repositories report
  health <owner/repo>         Repository health analysis
  compare <owner/repo>...     Compare repositories
  languages <owner/repo>      Language breakdown
  contributors <owner/repo>   Top contributors
  issues <query>              Search issues
  user <username>             User profile
  users <query>               Search users
  releases <owner/repo>       List releases
  rate-limit                  Show API rate limit
  serve                       Run MCP server (default when no command)

Options:
  --json                      Output raw JSON
  --language <lang>           Filter by programming language
  --since <daily|weekly|monthly>  Trending window
  --limit <n>                 Limit results (1-100)
  --state <open|closed|all>   Issue state filter
  --sort <field>              Sort field
  --help                      Show help
```

Example session:

```bash
# Find promising Rust projects from the last week
npx -y mcp-server-github-trend trend --language rust --since weekly --limit 10

# Get a health report before adopting a dependency
npx -y mcp-server-github-trend health lodash/lodash

# Compare two state-management libraries
npx -y mcp-server-github-trend compare reduxjs/redux pmndrs/zustand
```

---

## Tool matrix

| Tool | What it returns | Typical question |
|------|-----------------|------------------|
| `search_repositories` | Ranked list of repositories | "Find MCP servers written in Rust" |
| `get_repository` | Full repository metadata | "How many stars does X have?" |
| `get_readme` | Raw README markdown | "Show me the usage docs" |
| `get_user_repositories` | Latest repos from a user or org | "What has Google open-sourced lately?" |
| `get_trending_repositories` | Recently created popular repos | "Top new TypeScript projects this week" |
| `get_repository_languages` | Language breakdown by bytes | "What languages is this project mostly using?" |
| `get_repository_contributors` | Core contributors | "Who maintains this?" |
| `search_issues` | Issues and pull requests | "Find good first issues in Python" |
| `get_rate_limit` | Current API quota | "How many requests do I have left?" |
| `get_repository_health` | 0-100 health score with breakdown | "Is this project healthy?" |
| `compare_repositories` | Side-by-side comparison | "Which library should I choose?" |
| `get_trending_report` | Aggregated language and topic report | "What is trending in the Go ecosystem?" |
| `get_user_profile` | User or org profile | "Tell me about this maintainer" |
| `search_users` | Users or organizations | "Find active Rust maintainers" |
| `get_repository_releases` | Recent releases | "What changed in the last release?" |

---

## Reliability and performance

The server is designed to operate within GitHub's rate limits and recover from transient failures:

- **Caching**: in-memory TTL cache (default 60 seconds) reduces repeated calls for the same endpoint and parameters.
- **Retry logic**: exponential backoff with jitter handles intermittent network or API errors.
- **Timeouts**: every request is wrapped in an `AbortController` with a configurable timeout.
- **Rate-limit awareness**: `get_rate_limit` lets you monitor remaining quota; the client logs quota status in debug mode.
- **Minimal footprint**: the production Docker image is built from Node.js 22 Alpine; the package has no runtime dependencies beyond the MCP SDK and Zod.

---

## Security

- The server only reads public GitHub data by default. A Classic PAT with `public_repo` scope is sufficient for full functionality.
- Tokens are loaded from environment variables and are never logged or written to disk.
- All GitHub API communication happens over HTTPS.
- For CI or shared environments, use short-lived tokens with the minimum required scope and rotate them regularly.

---

## Environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `GITHUB_TOKEN` | — | Personal Access Token; recommended for higher rate limits |
| `GITHUB_API_BASE_URL` | `https://api.github.com` | Base URL, supports GHES or proxies |
| `GITHUB_REQUEST_TIMEOUT_MS` | `30000` | Request timeout in milliseconds |
| `GITHUB_MAX_RETRIES` | `3` | Retries for transient failures |
| `GITHUB_RETRY_DELAY_MS` | `1000` | Initial retry delay, exponential backoff |
| `GITHUB_CACHE_ENABLED` | `true` | Enable in-memory caching |
| `GITHUB_CACHE_TTL_MS` | `60000` | Cache TTL in milliseconds |
| `LOG_LEVEL` | `info` | `silent`, `error`, `warn`, `info`, or `debug` |

A classic PAT with `public_repo` scope is sufficient. If you only read public data, an unscoped classic token also works, though rate limits are lower.

---

## Docker

Build and run locally:

```bash
docker build -t mcp-server-github-trend .
docker run -e GITHUB_TOKEN=$GITHUB_TOKEN -i mcp-server-github-trend
```

Or use Docker Compose:

```bash
export GITHUB_TOKEN=ghp_xxxxxxxxxxxx
docker compose up
```

---

## Development

```bash
# Install dependencies
npm install

# Type check
npm run lint

# Build
npm run build

# Run tests
npm test

# Run smoke test against real GitHub API
npm run smoke

# Run CLI locally
node dist/index.js repo modelcontextprotocol/servers
```

CI runs lint, build, tests, and smoke on Node.js 18, 20, and 22. The release workflow publishes to npm automatically when a GitHub release is published.

---

## Roadmap

- [x] Core MCP tools and CLI
- [x] Repository health scoring and comparison
- [x] Trending aggregation and user search
- [x] Docker and automated npm publishing
- [ ] Optional persistent disk cache
- [ ] GitHub GraphQL backend for richer queries
- [ ] GitHub App authentication support
- [ ] Webhook-based trend alerts

---

## Contributing

Contributions are welcome. Please see [CONTRIBUTING.md](./CONTRIBUTING.md) for the development workflow and conventions.

Quick checklist for new tools:

1. Add data fetching in `src/github.ts`
2. Add formatting in `src/formatters.ts`
3. Register the tool in `src/tools.ts` with a Zod schema
4. Add analytics logic in `src/analytics.ts` if needed
5. Add tests and update the README tool matrix

---

## License

MIT License. See [LICENSE](./LICENSE) for details.
