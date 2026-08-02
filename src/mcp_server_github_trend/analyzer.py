"""Repository intelligence engine.

Computes health scores, detects technology stacks, summarizes READMEs,
and produces structured analysis reports that feed into solution planning.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Any

from mcp_server_github_trend.github_client import GitHubClient
from mcp_server_github_trend.models import (
    AnalysisReport,
    Contributor,
    HealthDimensions,
    Release,
    Repository,
    RepositoryHealth,
)
from mcp_server_github_trend.utils.i18n import t
from mcp_server_github_trend.utils.logging import get_logger

logger = get_logger(__name__)


class RepositoryAnalyzer:
    """Analyze a GitHub repository across multiple dimensions."""

    # Technology cues extracted from README text and topics.
    _STACK_PATTERNS: dict[str, list[str]] = {
        "python": ["python", "django", "flask", "fastapi", "poetry", "pip", "pytest"],
        "typescript": ["typescript", "ts-node", "nestjs", "next.js", "nextjs"],
        "javascript": ["javascript", "react", "vue", "angular", "node.js", "nodejs"],
        "go": ["golang", "go module", "gin", "echo"],
        "rust": ["rust", "cargo", "tokio", "actix"],
        "java": ["java", "spring", "maven", "gradle"],
        "docker": ["docker", "dockerfile", "kubernetes", "helm"],
        "database": ["postgresql", "mysql", "sqlite", "mongodb", "redis"],
        "ai": ["machine learning", "llm", "openai", "pytorch", "tensorflow"],
    }

    # Heuristic installation complexity cues.
    _COMPLEX_CUES: list[str] = [
        "docker compose",
        "kubernetes",
        "terraform",
        "makefile",
        "monorepo",
        "postgres",
        "redis",
        "kafka",
    ]
    _SIMPLE_CUES: list[str] = ["pip install", "npm install", "single file", "one-liner"]

    def __init__(self, github: GitHubClient) -> None:
        self.github = github

    async def analyze(
        self,
        owner: str,
        repo: str,
        *,
        with_readme: bool = True,
        with_contributors: bool = True,
        with_releases: bool = True,
    ) -> AnalysisReport:
        """Produce a deep analysis report for a repository."""
        logger.info("analyzer_start", owner=owner, repo=repo)

        repository = await self.github.get_repository(owner, repo)
        languages = await self.github.get_repository_languages(owner, repo)

        contributors: list[Contributor] = []
        if with_contributors:
            try:
                contributors = await self.github.get_repository_contributors(owner, repo, limit=10)
            except Exception as exc:  # noqa: BLE001
                logger.warning("contributors_fetch_failed", owner=owner, repo=repo, error=str(exc))

        releases: list[Release] = []
        if with_releases:
            try:
                releases = await self.github.get_repository_releases(owner, repo, limit=5)
            except Exception as exc:  # noqa: BLE001
                logger.warning("releases_fetch_failed", owner=owner, repo=repo, error=str(exc))

        readme = ""
        if with_readme:
            try:
                readme = await self.github.get_readme(owner, repo)
            except Exception as exc:  # noqa: BLE001
                logger.warning("readme_fetch_failed", owner=owner, repo=repo, error=str(exc))

        health = self._compute_health(repository, languages, contributors, releases, readme)
        detected_stack = self._detect_stack(repository, readme)
        setup_complexity = self._assess_setup_complexity(readme, detected_stack)
        risk_flags = self._collect_risk_flags(repository, releases, contributors)

        return AnalysisReport(
            repository=repository,
            health=health,
            languages=languages,
            top_contributors=contributors,
            recent_releases=releases,
            readme_summary=self._summarize_readme(readme),
            detected_stack=detected_stack,
            setup_complexity=setup_complexity,
            risk_flags=risk_flags,
        )

    def _compute_health(
        self,
        repo: Repository,
        languages: dict[str, float],
        contributors: list[Contributor],
        releases: list[Release],
        readme: str,
    ) -> RepositoryHealth:
        """Compute a multi-dimensional health score (0-100)."""
        popularity = self._score_popularity(repo)
        maintenance = self._score_maintenance(repo, releases)
        community = self._score_community(repo, contributors)
        quality = self._score_quality(repo, languages)
        documentation = self._score_documentation(repo, readme)

        score = int(
            popularity * 0.25
            + maintenance * 0.25
            + community * 0.20
            + quality * 0.15
            + documentation * 0.15
        )
        grade = self._score_to_grade(score)

        dimensions = HealthDimensions(
            popularity=round(popularity, 1),
            maintenance=round(maintenance, 1),
            community=round(community, 1),
            quality=round(quality, 1),
            documentation=round(documentation, 1),
        )

        summary_parts = [f"Health score {score} ({grade})"]
        if repo.archived:
            summary_parts.append("repository is archived")
        if not readme:
            summary_parts.append("missing README")
        summary = "; ".join(summary_parts)

        warnings: list[str] = []
        if repo.archived:
            warnings.append("Repository is archived and no longer maintained.")
        if repo.open_issues_count > 100 and repo.stargazers_count < 1000:
            warnings.append("High issue count relative to popularity.")
        if not readme:
            warnings.append("No README found; onboarding may be difficult.")
        if not releases:
            warnings.append("No published releases found.")

        return RepositoryHealth(
            score=score,
            grade=grade,
            dimensions=dimensions,
            summary=summary,
            warnings=warnings,
        )

    def _score_popularity(self, repo: Repository) -> float:
        """Score popularity based on stars and forks."""
        stars = repo.stargazers_count
        forks = repo.forks_count
        # Logarithmic scale: 100k stars -> ~100, 1k stars -> ~60, 10 stars -> ~20.
        star_score = min(100.0, max(0.0, 20 + 15 * (stars**0.3)))
        fork_score = min(100.0, max(0.0, 10 * (forks**0.3))) if forks else 0.0
        return float(min(100.0, star_score * 0.8 + fork_score * 0.2))

    def _score_maintenance(self, repo: Repository, releases: list[Release]) -> float:
        """Score recent maintenance activity."""
        now = datetime.now(tz=UTC)
        days_since_push = (now - repo.pushed_at).days if repo.pushed_at else 365

        # Updated within 30 days is excellent; > 2 years is poor.
        push_score = max(0.0, 100 - days_since_push * 0.4)

        release_score = 0.0
        if releases:
            latest = releases[0]
            if latest.published_at:
                days_since_release = (now - latest.published_at).days
                release_score = max(0.0, 100 - days_since_release * 0.3)
        else:
            release_score = 30.0  # penalize but not fatal

        if repo.archived:
            return 5.0
        return min(100.0, push_score * 0.7 + release_score * 0.3)

    def _score_community(self, repo: Repository, contributors: list[Contributor]) -> float:
        """Score community health."""
        if not contributors:
            return 30.0
        top_contribution = contributors[0].contributions
        total_contributions = sum(c.contributions for c in contributors)
        diversity = len(contributors)

        # Healthy projects have multiple contributors and not one lone hero.
        diversity_score = min(100.0, diversity * 15)
        concentration = top_contribution / total_contributions if total_contributions else 1.0
        bus_factor_score = max(0.0, 100 - concentration * 80)
        return min(100.0, diversity_score * 0.5 + bus_factor_score * 0.5)

    def _score_quality(self, repo: Repository, languages: dict[str, float]) -> float:
        """Score code quality heuristically."""
        score = 50.0
        # Presence of a license is a positive signal.
        if repo.license and repo.license.spdx_id:
            score += 20
        # Having topics indicates project metadata care.
        if repo.topics:
            score += 10
        # Language diversity is a moderate positive signal.
        if len(languages) > 1:
            score += 10
        # Too many open issues relative to stars is a negative signal.
        if repo.stargazers_count > 0 and repo.open_issues_count / repo.stargazers_count > 0.1:
            score -= 15
        return max(0.0, min(100.0, score))

    def _score_documentation(self, repo: Repository, readme: str) -> float:
        """Score documentation completeness."""
        if not readme:
            return 10.0
        score = 50.0
        length = len(readme)
        if length > 2000:
            score += 25
        elif length > 500:
            score += 15
        # Common documentation sections.
        sections = ["install", "usage", "example", "api", "contributing", "license"]
        readme_lower = readme.lower()
        matches = sum(1 for section in sections if section in readme_lower)
        score += matches * 5
        return min(100.0, score)

    def _score_to_grade(self, score: int) -> str:
        """Convert numeric score to letter grade."""
        if score >= 90:
            return "A"
        if score >= 80:
            return "B"
        if score >= 70:
            return "C"
        if score >= 60:
            return "D"
        return "F"

    def _detect_stack(self, repo: Repository, readme: str) -> list[str]:
        """Detect technology stack from topics and README."""
        text = " ".join(repo.topics).lower() + " " + readme.lower()
        found: list[str] = []
        for stack, cues in self._STACK_PATTERNS.items():
            if any(cue in text for cue in cues):
                found.append(stack)
        # Add the dominant GitHub language if not already captured.
        if repo.language and repo.language.lower() not in found:
            found.append(repo.language.lower())
        return found

    def _assess_setup_complexity(self, readme: str, detected_stack: list[str]) -> str:
        """Assess how hard the project is to set up."""
        readme_lower = readme.lower()
        complex_hits = sum(1 for cue in self._COMPLEX_CUES if cue in readme_lower)
        simple_hits = sum(1 for cue in self._SIMPLE_CUES if cue in readme_lower)

        if complex_hits > 2 or any(s in detected_stack for s in ("database", "docker")):
            return "complex"
        if simple_hits > 0 and complex_hits == 0:
            return "simple"
        return "moderate"

    def _collect_risk_flags(
        self,
        repo: Repository,
        releases: list[Release],
        contributors: list[Contributor],
    ) -> list[str]:
        """Collect potential risk flags."""
        flags: list[str] = []
        if repo.archived:
            flags.append("archived")
        if repo.fork:
            flags.append("fork")
        if not releases:
            flags.append("no-releases")
        if len(contributors) < 2:
            flags.append("low-bus-factor")
        if repo.open_issues_count > 50:
            flags.append("many-open-issues")
        return flags

    def _summarize_readme(self, readme: str, max_sentences: int = 3) -> str:
        """Extract the first few sentences from README as a summary."""
        if not readme:
            return ""
        # Strip markdown headers and code blocks.
        cleaned = re.sub(r"```[\s\S]*?```", "", readme)
        cleaned = re.sub(r"#+\s*", "", cleaned)
        sentences = re.split(r"(?<=[.!?。！？])\s+", cleaned.strip())
        summary_sentences = [s.strip() for s in sentences if s.strip()][:max_sentences]
        return " ".join(summary_sentences)

    @staticmethod
    def compare(reports: list[AnalysisReport], language: str = "zh") -> dict[str, Any]:
        """Compare multiple analysis reports and return a ranked summary."""
        from mcp_server_github_trend.models import Language

        lang = Language(language) if language in ("zh", "en") else Language.ZH
        ranked = sorted(reports, key=lambda r: r.health.score, reverse=True)
        return {
            "ranked": [
                {
                    "full_name": r.repository.full_name,
                    "score": r.health.score,
                    "grade": r.health.grade,
                    "language": r.repository.language,
                    "setup_complexity": r.setup_complexity,
                }
                for r in ranked
            ],
            "best": ranked[0].repository.full_name if ranked else None,
            "summary": f"{t('trending_report', lang)}: {len(ranked)} repositories evaluated.",
        }
