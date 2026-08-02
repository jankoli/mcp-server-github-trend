"""Application configuration via Pydantic Settings."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized settings with environment variable overrides."""

    model_config = SettingsConfigDict(
        env_prefix="OSS_AGENT_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # GitHub
    github_token: str | None = Field(default=None, description="GitHub Personal Access Token")
    github_api_base_url: str = Field(
        default="https://api.github.com", description="GitHub API base URL"
    )
    github_request_timeout: float = Field(default=30.0, description="Request timeout in seconds")
    github_max_retries: int = Field(
        default=3, ge=0, le=10, description="Max retries for transient failures"
    )
    github_retry_delay: float = Field(default=1.0, description="Initial retry delay in seconds")

    # Cache
    cache_enabled: bool = Field(default=True, description="Enable caching")
    cache_backend: Literal["memory", "disk", "redis"] = Field(
        default="memory", description="Cache backend"
    )
    cache_ttl: int = Field(default=300, description="Cache TTL in seconds")
    cache_disk_path: Path = Field(
        default=Path(".cache/oss_agent"), description="Disk cache directory"
    )
    cache_redis_url: str | None = Field(default=None, description="Redis URL")

    # Logging
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(default="INFO")
    log_json: bool = Field(default=False, description="Output logs as JSON")

    # Execution
    execution_enabled: bool = Field(
        default=False, description="Allow the agent to execute shell commands"
    )
    execution_allowlist: list[str] = Field(
        default_factory=lambda: ["git", "python", "pip", "npm", "uv"],
        description="Allowed command prefixes when execution is enabled",
    )
    execution_timeout: float = Field(
        default=120.0, description="Max command execution time in seconds"
    )
    execution_work_dir: Path = Field(
        default=Path(".oss_agent/workspace"), description="Working directory for executions"
    )

    # Metrics / Web
    metrics_enabled: bool = Field(default=True, description="Expose Prometheus metrics")
    web_enabled: bool = Field(default=False, description="Enable FastAPI dashboard")
    web_host: str = Field(default="127.0.0.1")
    web_port: int = Field(default=8080)

    # i18n
    default_language: Literal["zh", "en"] = Field(
        default="zh", description="Default output language"
    )

    @field_validator("execution_allowlist", mode="before")
    @classmethod
    def _parse_allowlist(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @field_validator("cache_disk_path", "execution_work_dir", mode="before")
    @classmethod
    def _parse_path(cls, value: str | Path) -> Path:
        return Path(value)


# Global settings instance, lazily loaded via function to support test overrides.
_settings: Settings | None = None


def get_settings() -> Settings:
    """Return the global settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def set_settings(settings: Settings) -> None:
    """Override the global settings instance (useful for tests)."""
    global _settings
    _settings = settings
