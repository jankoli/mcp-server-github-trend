"""Intent understanding engine.

Translates free-form user queries into structured problem statements
using lightweight heuristics and keyword extraction. The design is
intentionally deterministic and transparent so that it runs offline
without requiring an LLM endpoint, while remaining easy to swap for a
real NLP model later.
"""

from __future__ import annotations

from mcp_server_github_trend.models import Language, ProblemStatement
from mcp_server_github_trend.utils.i18n import t


class IntentEngine:
    """Extract structured intent from natural language queries."""

    # Goal keywords mapped to canonical goal labels.
    _GOAL_HINTS: dict[str, list[str]] = {
        "deploy": ["部署", "发布", "上线", "deploy", "host", "launch"],
        "integrate": ["集成", "接入", "对接", "integrate", "embed", "plugin"],
        "compare": ["对比", "比较", "vs", "compare", "versus", "difference"],
        "discover": ["发现", "推荐", "找", "discover", "find", "recommend", "search"],
        "evaluate": ["评估", "分析", "健康", "evaluate", "analyze", "assess", "health"],
        "fix": ["修复", "解决", "bug", "fix", "solve", "resolve"],
    }

    # Stack / language hints.
    _STACK_HINTS: list[tuple[str, list[str]]] = [
        ("python", ["python", "py", "django", "flask", "fastapi"]),
        ("typescript", ["typescript", "ts", "node", "nodejs", "nextjs", "nestjs"]),
        ("javascript", ["javascript", "js", "react", "vue", "angular"]),
        ("go", ["go", "golang"]),
        ("rust", ["rust", "cargo"]),
        ("java", ["java", "spring"]),
        ("cpp", ["c++", "cpp", "cmake"]),
        ("docker", ["docker", "container", "kubernetes", "k8s"]),
    ]

    # Constraint hints.
    _LICENSE_HINTS: list[str] = ["mit", "apache", "gpl", "bsd", "license"]
    _BUDGET_HINTS: list[str] = ["免费", "free", "开源", "open source", "self-hosted"]

    def __init__(self, default_language: Language = Language.ZH) -> None:
        self.default_language = default_language

    def parse(self, query: str, language: Language | None = None) -> ProblemStatement:
        """Parse a user query into a structured problem statement."""
        lang = language or self.default_language
        normalized = query.lower()

        goals = self._extract_goals(normalized)
        stack = self._extract_stack(normalized)
        constraints = self._extract_constraints(normalized)
        urgency = self._extract_urgency(normalized)

        # If no explicit goal was found, default to discover/evaluate.
        if not goals:
            goals = ["discover", "evaluate"]

        return ProblemStatement(
            original_query=query,
            goals=goals,
            constraints=constraints,
            preferred_stack=stack,
            urgency=urgency,
            language=lang,
        )

    def _extract_goals(self, text: str) -> list[str]:
        """Detect high-level user goals."""
        found: list[str] = []
        for goal, hints in self._GOAL_HINTS.items():
            if any(hint in text for hint in hints):
                found.append(goal)
        return list(dict.fromkeys(found))  # preserve order, dedupe

    def _extract_stack(self, text: str) -> list[str]:
        """Detect preferred technology stack."""
        found: list[str] = []
        for stack, hints in self._STACK_HINTS:
            if any(hint in text for hint in hints):
                found.append(stack)
        return found

    def _extract_constraints(self, text: str) -> list[str]:
        """Detect constraints such as license, budget, self-hosted."""
        constraints: list[str] = []
        for hint in self._LICENSE_HINTS:
            if hint in text:
                constraints.append(f"license:{hint}")
        for hint in self._BUDGET_HINTS:
            if hint in text:
                constraints.append("budget:free-or-open-source")
                break
        return constraints

    def _extract_urgency(self, text: str) -> str:
        """Detect urgency level."""
        low = ["慢慢", "不急", "以后", "low priority", "later"]
        high = ["紧急", "马上", "立刻", "urgent", "asap", "immediately"]
        if any(word in text for word in low):
            return "low"
        # Use word boundary for "急" to avoid matching "不急".
        if "\u6025" in text and "不急" not in text:
            return "high"
        if any(word in text for word in high):
            return "high"
        return "normal"

    def summarize(self, problem: ProblemStatement) -> str:
        """Produce a human-readable summary of the parsed intent."""
        lang = problem.language
        parts = [
            f"{t('goals', lang)}: {', '.join(problem.goals)}",
            f"{t('stack', lang)}: {', '.join(problem.preferred_stack) or 'any'}",
            f"{t('constraints', lang)}: {', '.join(problem.constraints) or 'none'}",
            f"{t('urgency', lang)}: {problem.urgency}",
        ]
        return "\n".join(parts)


# Add a few i18n keys used only by the intent summarizer.
def _extend_i18n() -> None:
    from mcp_server_github_trend.utils import i18n

    i18n.TRANSLATIONS["zh"].update(
        {
            "goals": "目标",
            "stack": "技术栈",
            "constraints": "约束",
            "urgency": "紧急程度",
        }
    )
    i18n.TRANSLATIONS["en"].update(
        {
            "goals": "Goals",
            "stack": "Stack",
            "constraints": "Constraints",
            "urgency": "Urgency",
        }
    )


_extend_i18n()
