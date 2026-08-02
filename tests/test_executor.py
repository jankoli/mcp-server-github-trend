"""Tests for the command executor."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from mcp_server_github_trend.config import Settings
from mcp_server_github_trend.executor import CommandExecutor
from mcp_server_github_trend.models import (
    PlanStep,
)


@pytest.fixture
def executor(tmp_path: Path) -> CommandExecutor:
    settings = Settings(
        execution_enabled=True,
        execution_work_dir=tmp_path / "workspace",
        execution_timeout=5.0,
        execution_allowlist=["git", "python", "echo"],
    )
    return CommandExecutor(settings)


async def test_execute_allowed_command(executor: CommandExecutor, tmp_path: Path) -> None:
    step = PlanStep(order=1, description="say hi", command="echo hello")
    result = await executor.execute_step(step)

    assert result.success
    assert result.exit_code == 0
    assert "hello" in result.stdout
    assert result.step == step


async def test_execute_disabled_by_default(sample_analysis: Any) -> None:
    settings = Settings(execution_enabled=False)
    executor = CommandExecutor(settings)
    step = PlanStep(order=1, description="noop", command="echo hi")
    result = await executor.execute_step(step)

    assert not result.success
    assert "disabled" in result.stderr


async def test_execute_disallowed_command(executor: CommandExecutor) -> None:
    step = PlanStep(order=1, description="danger", command="rm -rf /")
    result = await executor.execute_step(step)

    assert not result.success
    assert "not allowed" in result.stderr


async def test_execute_empty_command(executor: CommandExecutor) -> None:
    step = PlanStep(order=1, description="empty", command="")
    result = await executor.execute_step(step)

    assert result.success
    assert result.exit_code == 0


async def test_execute_timeout(executor: CommandExecutor) -> None:
    step = PlanStep(order=1, description="sleep", command="python -c 'import time; time.sleep(10)'")
    result = await executor.execute_step(step)

    assert not result.success
    assert "timed out" in result.stderr


async def test_is_allowed_empty_command(executor: CommandExecutor) -> None:
    assert executor.is_allowed("") is True
    assert executor.is_allowed("   ") is True


async def test_verify_step_simple(executor: CommandExecutor) -> None:
    step = PlanStep(order=1, description="check", command="echo ok", verification="output exists")
    result = await executor.execute_step(step)
    assert await executor.verify_step(step, result) is True
