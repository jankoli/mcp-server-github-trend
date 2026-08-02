"""Tests for internationalization helpers."""

from __future__ import annotations

from mcp_server_github_trend.models import Language
from mcp_server_github_trend.utils.i18n import t


def test_translate_known_keys() -> None:
    assert t("stars", Language.ZH) == "Star 数"
    assert t("stars", Language.EN) == "Stars"


def test_translate_fallback_to_key() -> None:
    assert t("missing_key", Language.EN) == "missing_key"


def test_translate_default_language() -> None:
    assert t("health_score") == "健康评分"
