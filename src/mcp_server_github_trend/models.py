"""Pydantic domain models."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field, HttpUrl


class Language(StrEnum):
    """Supported output languages."""

    ZH = "zh"
    EN = "en"


class ProblemStatement(BaseModel):
    """Structured representation of a user request."""

    original_query: str = Field(description="Original user query")
    goals: list[str] = Field(default_factory=list, description="Extracted goals")
    constraints: list[str] = Field(
        default_factory=list, description="Constraints such as stack, budget, license"
    )
    preferred_stack: list[str] = Field(
        default_factory=list, description="Preferred programming languages or frameworks"
    )
    urgency: str = Field(default="normal", description="Urgency level: low, normal, high")
    language: Language = Field(default=Language.ZH, description="Preferred response language")


class RepositoryOwner(BaseModel):
    """GitHub repository owner."""

    login: str
    id: int
    avatar_url: str | None = None
    html_url: str | None = None


class License(BaseModel):
    """Repository license."""

    name: str | None = None
    spdx_id: str | None = None


class Repository(BaseModel):
    """GitHub repository metadata."""

    id: int
    node_id: str
    name: str
    full_name: str
    owner: RepositoryOwner
    description: str | None = None
    html_url: HttpUrl
    stargazers_count: int = 0
    watchers_count: int = 0
    forks_count: int = 0
    open_issues_count: int = 0
    language: str | None = None
    topics: list[str] = Field(default_factory=list)
    license: License | None = None
    created_at: datetime
    updated_at: datetime
    pushed_at: datetime | None = None
    archived: bool = False
    fork: bool = False


class Contributor(BaseModel):
    """Repository contributor."""

    login: str
    id: int
    avatar_url: str | None = None
    html_url: str | None = None
    contributions: int = 0


class Release(BaseModel):
    """GitHub release."""

    id: int
    tag_name: str
    name: str | None = None
    body: str | None = None
    html_url: str
    published_at: datetime | None = None
    draft: bool = False
    prerelease: bool = False
    author_login: str | None = None


class Issue(BaseModel):
    """GitHub issue or pull request."""

    id: int
    number: int
    title: str
    state: str
    html_url: str
    user_login: str | None = None
    created_at: datetime
    updated_at: datetime
    comments: int = 0
    body: str | None = None
    labels: list[str] = Field(default_factory=list)


class SearchResult(BaseModel):
    """Generic search result wrapper."""

    total_count: int
    items: list[Any]


class HealthDimensions(BaseModel):
    """Repository health score dimensions."""

    popularity: float
    maintenance: float
    community: float
    quality: float
    documentation: float


class RepositoryHealth(BaseModel):
    """Computed repository health."""

    score: int = Field(ge=0, le=100)
    grade: str = Field(pattern=r"^[A-F]$")
    dimensions: HealthDimensions
    summary: str
    warnings: list[str] = Field(default_factory=list)


class AnalysisReport(BaseModel):
    """Deep repository analysis report."""

    repository: Repository
    health: RepositoryHealth
    languages: dict[str, float]
    top_contributors: list[Contributor]
    recent_releases: list[Release]
    readme_summary: str | None = None
    detected_stack: list[str] = Field(default_factory=list)
    setup_complexity: str = Field(default="unknown", description="simple, moderate, complex")
    risk_flags: list[str] = Field(default_factory=list)


class SolutionCandidate(BaseModel):
    """Candidate solution for a problem."""

    repository: Repository
    analysis: AnalysisReport
    relevance_score: float = Field(ge=0, le=100)
    estimated_effort: str = Field(default="unknown")
    pros: list[str] = Field(default_factory=list)
    cons: list[str] = Field(default_factory=list)


class PlanStep(BaseModel):
    """Single step in a solution plan."""

    order: int
    description: str
    command: str | None = None
    verification: str | None = None
    rollback: str | None = None


class SolutionPlan(BaseModel):
    """Generated deployment/integration plan."""

    problem: ProblemStatement
    candidate: SolutionCandidate
    steps: list[PlanStep]
    estimated_minutes: int | None = None
    risk_level: str = Field(default="low", description="low, medium, high")
    prerequisites: list[str] = Field(default_factory=list)


class ExecutionResult(BaseModel):
    """Result of executing a plan step."""

    step: PlanStep
    success: bool
    stdout: str = ""
    stderr: str = ""
    exit_code: int | None = None
    duration_seconds: float = 0.0


class VerifiedSolution(BaseModel):
    """Final verified solution result."""

    plan: SolutionPlan
    execution_results: list[ExecutionResult]
    overall_success: bool
    summary: str
