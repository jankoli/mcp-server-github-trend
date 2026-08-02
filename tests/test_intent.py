"""Tests for the intent engine."""

from __future__ import annotations

import pytest

from mcp_server_github_trend.intent import IntentEngine
from mcp_server_github_trend.models import Language


@pytest.fixture
def engine() -> IntentEngine:
    return IntentEngine(default_language=Language.ZH)


def test_parse_discover_goal(engine: IntentEngine) -> None:
    problem = engine.parse("推荐一些 Python 的后端框架")
    assert "discover" in problem.goals
    assert "python" in problem.preferred_stack


def test_parse_deploy_goal(engine: IntentEngine) -> None:
    problem = engine.parse("部署一个 React 应用到服务器")
    assert "deploy" in problem.goals
    assert "javascript" in problem.preferred_stack or "typescript" in problem.preferred_stack


def test_parse_urgency(engine: IntentEngine) -> None:
    problem = engine.parse(" urgently need a docker logging solution")
    assert problem.urgency == "high"


def test_parse_default_language(engine: IntentEngine) -> None:
    problem = engine.parse("find go libraries")
    assert problem.language == Language.ZH


def test_parse_constraints(engine: IntentEngine) -> None:
    problem = engine.parse("找一个免费的 MIT license Python 工具")
    assert any("license" in c for c in problem.constraints)
    assert any("budget" in c for c in problem.constraints)


def test_parse_low_urgency(engine: IntentEngine) -> None:
    problem = engine.parse("慢慢找一个日志方案，不急")
    assert problem.urgency == "low"


def test_parse_compare_goal(engine: IntentEngine) -> None:
    problem = engine.parse("对比一下 FastAPI 和 Flask")
    assert "compare" in problem.goals


def test_summarize(engine: IntentEngine) -> None:
    problem = engine.parse("部署 Python 服务")
    summary = engine.summarize(problem)
    assert "目标" in summary
    assert "deploy" in summary
