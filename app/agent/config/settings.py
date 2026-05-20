"""Settings for the Washing Machine agent service."""

from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


AGENT_LOG_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}


class AgentSettings(BaseSettings):
    """Typed runtime settings for the dedicated LangChain agent service."""

    agent_api_base_url: str = "http://api:8000"
    agent_api_timeout_seconds: float = Field(default=30.0, gt=0)
    agent_llm_model: str = "gpt-4.1-mini"
    agent_llm_api_key: str = ""
    agent_llm_base_url: str = ""
    agent_llm_temperature: float = 0.0
    agent_llm_timeout_seconds: int = 30
    agent_recursion_limit: int = 12
    agent_max_messages: int = 20
    agent_max_message_chars: int = 12_000
    agent_reflection_enabled: bool = True
    agent_progress_enabled: bool = True
    agent_name: str = "Washing Machine Agent"
    agent_log_level: str = "INFO"
    agent_prometheus_enabled: bool = True
    agent_prometheus_path: str = "/metrics"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @field_validator("agent_llm_temperature")
    @classmethod
    def validate_temperature(cls, value: float) -> float:
        """Keep sampling inside the range supported by OpenAI-compatible APIs."""
        if value < 0 or value > 2:
            raise ValueError("agent_llm_temperature must be between 0 and 2")
        return value

    @field_validator(
        "agent_llm_timeout_seconds",
        "agent_recursion_limit",
        "agent_max_messages",
        "agent_max_message_chars",
    )
    @classmethod
    def validate_positive_int(cls, value: int) -> int:
        """Require positive numeric guardrails."""
        if value <= 0:
            raise ValueError("agent numeric guardrails must be greater than 0")
        return value

    @field_validator("agent_api_base_url")
    @classmethod
    def validate_api_base_url(cls, value: str) -> str:
        """Require a non-empty product API base URL."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("agent_api_base_url must not be empty")
        return cleaned

    @field_validator("agent_log_level")
    @classmethod
    def validate_log_level(cls, value: str) -> str:
        """Normalize and validate the agent log level."""
        cleaned = value.strip().upper()
        if cleaned not in AGENT_LOG_LEVELS:
            raise ValueError("agent_log_level must be one of DEBUG, INFO, WARNING, ERROR, CRITICAL")
        return cleaned

    @field_validator("agent_prometheus_path")
    @classmethod
    def validate_prometheus_path(cls, value: str) -> str:
        """Require an absolute unprefixed scrape path."""
        cleaned = value.strip()
        if not cleaned.startswith("/"):
            raise ValueError("agent_prometheus_path must start with /")
        if "?" in cleaned or "#" in cleaned:
            raise ValueError("agent_prometheus_path must not include query string or fragment")
        return cleaned


@lru_cache
def get_agent_settings() -> AgentSettings:
    """Return cached agent settings."""
    return AgentSettings()
