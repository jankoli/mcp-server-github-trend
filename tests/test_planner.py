"""Tests for the solution planner."""

from __future__ import annotations

from typing import Any

import pytest

from mcp_server_github_trend.models import Language, PlanStep, ProblemStatement
from mcp_server_github_trend.planner import SolutionPlanner


@pytest.fixture
def planner() -> SolutionPlanner:
    return SolutionPlanner()


@pytest.fixture
def problem() -> ProblemStatement:
    return ProblemStatement(
        original_query="部署一个 Python 后端服务",
        goals=["deploy"],
        preferred_stack=["python"],
        language=Language.ZH,
    )


async def test_plan_requires_candidate(planner: SolutionPlanner) -> None:
    with pytest.raises(ValueError, match="At least one candidate"):
        planner.plan(ProblemStatement(original_query="x", language=Language.ZH), candidates=[])


async def test_plan_generates_steps(
    planner: SolutionPlanner, problem: ProblemStatement, sample_analysis: Any
) -> None:
    plan = planner.plan(problem, [sample_analysis])

    assert plan.candidate.repository.full_name == "owner/sample"
    assert any("部署" in step.description for step in plan.steps)
    assert plan.estimated_minutes == 10
    assert plan.risk_level == "low"


async def test_plan_includes_deploy_step_for_deploy_goal(
    planner: SolutionPlanner, problem: ProblemStatement, sample_analysis: Any
) -> None:
    plan = planner.plan(problem, [sample_analysis])
    orders = [step.order for step in plan.steps]
    assert 6 in orders


async def test_plan_dependency_command(planner: SolutionPlanner, sample_analysis: Any) -> None:
    step = PlanStep(
        order=1, description="install", command=planner._dependency_command(sample_analysis)
    )
    assert "pip install" in (step.command or "")


async def test_plan_prerequisites(
    planner: SolutionPlanner, problem: ProblemStatement, sample_analysis: Any
) -> None:
    plan = planner.plan(problem, [sample_analysis])
    assert any("Python" in prereq for prereq in plan.prerequisites)


async def test_plan_english_output(planner: SolutionPlanner, sample_analysis: Any) -> None:
    en_problem = ProblemStatement(
        original_query="deploy a python service",
        goals=["deploy"],
        preferred_stack=["python"],
        language=Language.EN,
    )
    plan = planner.plan(en_problem, [sample_analysis])
    assert plan.steps[0].description == "Clone the repository locally"
