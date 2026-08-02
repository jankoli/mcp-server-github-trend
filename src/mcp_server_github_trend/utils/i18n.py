"""Internationalization helpers."""

from __future__ import annotations

from mcp_server_github_trend.models import Language

TRANSLATIONS: dict[str, dict[str, str]] = {
    "zh": {
        "health_score": "健康评分",
        "grade": "等级",
        "popularity": "流行度",
        "maintenance": "维护活跃度",
        "community": "社区活跃度",
        "quality": "代码质量",
        "documentation": "文档完善度",
        "stars": "Star 数",
        "forks": "Fork 数",
        "issues": "Issues",
        "language": "主要语言",
        "license": "许可证",
        "created": "创建时间",
        "updated": "更新时间",
        "trending_report": "趋势报告",
        "solution_plan": "解决方案规划",
        "execution_result": "执行结果",
        "success": "成功",
        "failure": "失败",
        "risk_low": "低风险",
        "risk_medium": "中风险",
        "risk_high": "高风险",
        "estimated_effort": "预估工作量",
        "prerequisites": "前置条件",
    },
    "en": {
        "health_score": "Health Score",
        "grade": "Grade",
        "popularity": "Popularity",
        "maintenance": "Maintenance",
        "community": "Community",
        "quality": "Quality",
        "documentation": "Documentation",
        "stars": "Stars",
        "forks": "Forks",
        "issues": "Issues",
        "language": "Language",
        "license": "License",
        "created": "Created",
        "updated": "Updated",
        "trending_report": "Trending Report",
        "solution_plan": "Solution Plan",
        "execution_result": "Execution Result",
        "success": "Success",
        "failure": "Failure",
        "risk_low": "Low Risk",
        "risk_medium": "Medium Risk",
        "risk_high": "High Risk",
        "estimated_effort": "Estimated Effort",
        "prerequisites": "Prerequisites",
    },
}


def t(key: str, language: Language = Language.ZH) -> str:
    """Translate a key into the target language."""
    return TRANSLATIONS.get(language.value, TRANSLATIONS["zh"]).get(key, key)
