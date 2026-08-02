"""Solution planning engine.

Turns a structured problem statement and a ranked list of candidate
repositories into an actionable deployment or integration plan.
"""

from __future__ import annotations

from mcp_server_github_trend.models import (
    AnalysisReport,
    Language,
    PlanStep,
    ProblemStatement,
    SolutionCandidate,
    SolutionPlan,
)
from mcp_server_github_trend.utils.i18n import t


class SolutionPlanner:
    """Generate step-by-step plans for adopting an open-source project."""

    # Mapping from detected setup complexity to estimated effort labels.
    _EFFORT_LABELS: dict[str, dict[str, str]] = {
        "zh": {
            "simple": "约 10 分钟",
            "moderate": "约 30-60 分钟",
            "complex": "约 1-4 小时",
            "unknown": "未知",
        },
        "en": {
            "simple": "~10 minutes",
            "moderate": "~30-60 minutes",
            "complex": "~1-4 hours",
            "unknown": "unknown",
        },
    }

    def plan(
        self,
        problem: ProblemStatement,
        candidates: list[AnalysisReport],
        max_candidates: int = 3,
    ) -> SolutionPlan:
        """Generate a plan for the top candidate."""
        if not candidates:
            raise ValueError("At least one candidate is required to create a plan")

        ranked = sorted(candidates, key=lambda r: r.health.score, reverse=True)[:max_candidates]
        chosen = ranked[0]
        candidate = self._build_candidate(chosen, problem)

        steps = self._generate_steps(chosen, problem)
        risk_level = self._assess_risk(chosen, problem)
        prerequisites = self._derive_prerequisites(chosen, problem)
        estimated_minutes = self._estimate_minutes(chosen.setup_complexity)

        return SolutionPlan(
            problem=problem,
            candidate=candidate,
            steps=steps,
            estimated_minutes=estimated_minutes,
            risk_level=risk_level,
            prerequisites=prerequisites,
        )

    def _build_candidate(
        self, report: AnalysisReport, problem: ProblemStatement
    ) -> SolutionCandidate:
        """Build a solution candidate from an analysis report."""
        repo = report.repository
        lang = problem.language

        pros = [
            f"{t('health_score', lang)} {report.health.score} ({report.health.grade})",
            f"{t('stars', lang)}: {repo.stargazers_count:,}",
        ]
        if repo.license and repo.license.spdx_id:
            pros.append(f"{t('license', lang)}: {repo.license.spdx_id}")
        if report.detected_stack:
            pros.append(f"{t('language', lang)}: {', '.join(report.detected_stack)}")

        cons = list(report.health.warnings)
        if report.setup_complexity == "complex":
            cons.append(
                "Requires multi-service or infrastructure setup."
                if lang.value == "en"
                else "需要多服务或基础设施部署。"
            )

        return SolutionCandidate(
            repository=repo,
            analysis=report,
            relevance_score=report.health.score,
            estimated_effort=self._effort_label(report.setup_complexity, lang),
            pros=pros,
            cons=cons,
        )

    def _generate_steps(self, report: AnalysisReport, problem: ProblemStatement) -> list[PlanStep]:
        """Generate ordered plan steps."""
        lang = problem.language
        repo = report.repository
        repo_url = str(repo.html_url)
        is_zh = lang.value == "zh"

        steps: list[PlanStep] = [
            PlanStep(
                order=1,
                description=("克隆仓库到本地" if is_zh else "Clone the repository locally"),
                command=f"git clone {repo_url}.git",
                verification=(
                    "目录存在且包含 README" if is_zh else "Directory exists and contains README"
                ),
                rollback=("删除克隆目录" if is_zh else "Remove cloned directory"),
            ),
            PlanStep(
                order=2,
                description=(
                    "查看 README 和依赖说明"
                    if is_zh
                    else "Review README and dependency instructions"
                ),
                command="cat README.md",
                verification=(
                    "能够理解安装步骤" if is_zh else "Able to understand installation steps"
                ),
            ),
            PlanStep(
                order=3,
                description=("安装项目依赖" if is_zh else "Install project dependencies"),
                command=self._dependency_command(report),
                verification=("依赖安装无报错" if is_zh else "Dependencies install without errors"),
                rollback=(
                    "清理虚拟环境或 node_modules"
                    if is_zh
                    else "Clean virtual environment or node_modules"
                ),
            ),
            PlanStep(
                order=4,
                description=(
                    "运行最小可复现示例" if is_zh else "Run the minimal reproducible example"
                ),
                command=self._run_command(report),
                verification=(
                    "示例输出符合预期" if is_zh else "Example output matches expectations"
                ),
            ),
            PlanStep(
                order=5,
                description=(
                    "验证与现有项目集成" if is_zh else "Verify integration with existing project"
                ),
                command="",
                verification=(
                    "功能正常且无关键报错" if is_zh else "Features work and no critical errors"
                ),
            ),
        ]

        # Add a deployment step only if the user's goal is to deploy.
        if "deploy" in problem.goals:
            steps.append(
                PlanStep(
                    order=6,
                    description=("部署到目标环境" if is_zh else "Deploy to target environment"),
                    command="",
                    verification=(
                        "服务可达且健康检查通过"
                        if is_zh
                        else "Service reachable and health checks pass"
                    ),
                    rollback=("回滚到上一版本" if is_zh else "Roll back to previous version"),
                )
            )

        return steps

    def _dependency_command(self, report: AnalysisReport) -> str:
        """Heuristic dependency install command."""
        stack = report.detected_stack
        if "python" in stack:
            return "pip install -r requirements.txt || pip install -e ."
        if "typescript" in stack or "javascript" in stack:
            return "npm install"
        if "go" in stack:
            return "go mod download"
        if "rust" in stack:
            return "cargo build"
        if "java" in stack:
            return "./mvnw install || ./gradlew build"
        return ""

    def _run_command(self, report: AnalysisReport) -> str:
        """Heuristic run command."""
        stack = report.detected_stack
        if "python" in stack:
            return "python -m pytest || python main.py"
        if "typescript" in stack or "javascript" in stack:
            return "npm run start || npm run dev"
        if "go" in stack:
            return "go run . || go test ./..."
        if "rust" in stack:
            return "cargo run || cargo test"
        if "java" in stack:
            return "./mvnw spring-boot:run || ./gradlew bootRun"
        return ""

    def _assess_risk(self, report: AnalysisReport, problem: ProblemStatement) -> str:
        """Assess overall risk level."""
        if report.health.score >= 80 and report.setup_complexity != "complex":
            return "low"
        if report.health.score >= 60 and "archived" not in report.risk_flags:
            return "medium"
        return "high"

    def _derive_prerequisites(self, report: AnalysisReport, problem: ProblemStatement) -> list[str]:
        """Derive prerequisites from stack and goals."""
        prereqs: list[str] = []
        stack = report.detected_stack
        is_zh = problem.language.value == "zh"

        if "docker" in stack or "database" in stack:
            prereqs.append("Docker & Docker Compose" if not is_zh else "Docker 与 Docker Compose")
        if "python" in stack:
            prereqs.append("Python 3.11+" if not is_zh else "Python 3.11+")
        if "typescript" in stack or "javascript" in stack:
            prereqs.append("Node.js 18+" if not is_zh else "Node.js 18+")
        if "go" in stack:
            prereqs.append("Go 1.22+" if not is_zh else "Go 1.22+")
        if "rust" in stack:
            prereqs.append("Rust toolchain" if not is_zh else "Rust 工具链")
        if "java" in stack:
            prereqs.append("JDK 17+" if not is_zh else "JDK 17+")
        if not prereqs:
            prereqs.append("Read README carefully" if not is_zh else "仔细阅读 README")
        return prereqs

    def _estimate_minutes(self, complexity: str) -> int | None:
        """Estimate setup time in minutes."""
        mapping = {
            "simple": 10,
            "moderate": 45,
            "complex": 120,
        }
        return mapping.get(complexity)

    def _effort_label(self, complexity: str, language: Language) -> str:
        """Return localized effort label."""
        return self._EFFORT_LABELS.get(language.value, self._EFFORT_LABELS["en"]).get(
            complexity, self._EFFORT_LABELS["en"]["unknown"]
        )
