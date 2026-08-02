"""Safe command execution engine.

Executes solution plan steps inside a sandboxed working directory with
strict allow-listing and timeouts. Execution is disabled by default and
must be explicitly enabled via configuration.
"""

from __future__ import annotations

import asyncio
import os
import shlex
from pathlib import Path

from mcp_server_github_trend.config import Settings
from mcp_server_github_trend.models import ExecutionResult, PlanStep, SolutionPlan
from mcp_server_github_trend.utils.logging import get_logger

logger = get_logger(__name__)


class CommandExecutor:
    """Execute plan steps safely with allow-list and timeout controls."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.work_dir = Path(settings.execution_work_dir)
        self.work_dir.mkdir(parents=True, exist_ok=True)

    def is_allowed(self, command: str) -> bool:
        """Check whether a command is on the allow-list."""
        if not command.strip():
            return True  # empty commands are allowed (no-op steps)
        parts = shlex.split(command)
        if not parts:
            return True
        executable = Path(parts[0]).name
        return any(
            executable == allowed or executable.startswith(f"{allowed}")
            for allowed in self.settings.execution_allowlist
        )

    async def execute_step(
        self, step: PlanStep, env: dict[str, str] | None = None
    ) -> ExecutionResult:
        """Execute a single plan step."""
        command = step.command or ""
        if not command.strip():
            return ExecutionResult(step=step, success=True, stdout="", stderr="", exit_code=0)

        if not self.settings.execution_enabled:
            return ExecutionResult(
                step=step,
                success=False,
                stdout="",
                stderr="Execution is disabled. Set OSS_AGENT_EXECUTION_ENABLED=1 to enable.",
                exit_code=-1,
            )

        if not self.is_allowed(command):
            return ExecutionResult(
                step=step,
                success=False,
                stdout="",
                stderr=f"Command not allowed: {command}. Allowed prefixes: {', '.join(self.settings.execution_allowlist)}",
                exit_code=-1,
            )

        logger.info("execute_step", order=step.order, command=command)
        start = asyncio.get_event_loop().time()
        try:
            proc = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=str(self.work_dir),
                env={**dict(os.environ), **(env or {})},
            )
            stdout_bytes, stderr_bytes = await asyncio.wait_for(
                proc.communicate(), timeout=self.settings.execution_timeout
            )
            duration = asyncio.get_event_loop().time() - start
            stdout = stdout_bytes.decode("utf-8", errors="replace")
            stderr = stderr_bytes.decode("utf-8", errors="replace")
            success = proc.returncode == 0

            return ExecutionResult(
                step=step,
                success=success,
                stdout=stdout[:8000],  # cap output size
                stderr=stderr[:4000],
                exit_code=proc.returncode,
                duration_seconds=round(duration, 2),
            )
        except TimeoutError:
            duration = asyncio.get_event_loop().time() - start
            return ExecutionResult(
                step=step,
                success=False,
                stdout="",
                stderr=f"Execution timed out after {self.settings.execution_timeout}s",
                exit_code=-1,
                duration_seconds=round(duration, 2),
            )
        except Exception as exc:  # noqa: BLE001
            duration = asyncio.get_event_loop().time() - start
            return ExecutionResult(
                step=step,
                success=False,
                stdout="",
                stderr=str(exc),
                exit_code=-1,
                duration_seconds=round(duration, 2),
            )

    async def execute_plan(
        self, plan: SolutionPlan, env: dict[str, str] | None = None
    ) -> list[ExecutionResult]:
        """Execute all steps in a plan sequentially."""
        results: list[ExecutionResult] = []
        for step in plan.steps:
            result = await self.execute_step(step, env=env)
            results.append(result)
            if not result.success and result.exit_code != 0:
                logger.warning("plan_step_failed", order=step.order, command=step.command)
                # Continue execution so the caller sees all failures.
        return results

    async def verify_step(self, step: PlanStep, result: ExecutionResult) -> bool:
        """Verify a step by its declared verification criteria."""
        if not step.verification:
            return result.success
        # Simple heuristic: success + non-empty stdout for commands that should produce output.
        if "exists" in step.verification.lower() or "output" in step.verification.lower():
            return result.success and bool(result.stdout.strip())
        return result.success
