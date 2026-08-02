# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- ASCII banner and expanded README sections for use cases, reliability, and security.
- GitHub issue and pull request templates.

## [2.0.0] - 2026-08-02

### Added

- 15 MCP tools including repository health scoring, comparison, trending reports, user profiles, user search, and release tracking.
- Standalone CLI with support for JSON output, language filtering, and configurable limits.
- Repository health scoring model combining popularity, maintenance, community, quality, and documentation signals.
- Trending aggregation with language distribution and topic clustering.
- In-memory TTL cache and structured logging.
- Exponential backoff retry logic with configurable timeouts.
- Docker and Docker Compose support.
- GitHub Actions CI/CD for testing and automated npm releases.
- Vitest test suite covering config, cache, formatters, and analytics.
- Contribution guidelines and Dependabot configuration.

## [1.0.0] - 2026-08-02

### Added

- Initial MCP server with 5 core tools for GitHub trending and repository search.
- Basic GitHub API client with token-based authentication.
