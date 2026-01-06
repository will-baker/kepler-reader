"""Application settings loaded from environment."""

from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from kepler.config.constants import (
    KEPLER_HOME,
    ORCHESTRATOR_MODEL,
    CURATOR_MODEL,
    FEEDBACK_MODEL,
    OPENAI_DEEP_RESEARCH_MODEL,
    GEMINI_DEEP_RESEARCH_AGENT,
    XAI_MODEL,
    ORCHESTRATOR_TIMEOUT,
    CURATOR_TIMEOUT,
    SCOUT_TIMEOUT,
    EXTRACTION_TIMEOUT,
    OPENAI_CLIENT_TIMEOUT,
)


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="KEPLER_",
        extra="ignore",
    )

    # API Keys (required)
    anthropic_api_key: str = Field(
        ...,
        validation_alias="ANTHROPIC_API_KEY",
        description="Anthropic API key for orchestrator and curator",
    )
    openai_api_key: str = Field(
        ...,
        validation_alias="OPENAI_API_KEY",
        description="OpenAI API key for deep research scout",
    )
    google_api_key: str = Field(
        ...,
        validation_alias="GOOGLE_API_KEY",
        description="Google API key for Gemini deep research scout",
    )
    xai_api_key: str = Field(
        ...,
        validation_alias="XAI_API_KEY",
        description="xAI API key for X/Twitter scout",
    )

    # Paths
    kepler_home: Path = Field(
        default=KEPLER_HOME,
        description="Root directory for Kepler configuration and data",
    )

    # Model configuration
    orchestrator_model: str = Field(
        default=ORCHESTRATOR_MODEL,
        description="Model for orchestrator agent",
    )
    curator_model: str = Field(
        default=CURATOR_MODEL,
        description="Model for curator agent",
    )
    feedback_model: str = Field(
        default=FEEDBACK_MODEL,
        description="Model for see-less feedback generation",
    )
    openai_deep_research_model: str = Field(
        default=OPENAI_DEEP_RESEARCH_MODEL,
        description="OpenAI model for deep research",
    )
    gemini_deep_research_agent: str = Field(
        default=GEMINI_DEEP_RESEARCH_AGENT,
        description="Gemini agent for deep research",
    )
    xai_model: str = Field(
        default=XAI_MODEL,
        description="xAI model for X search",
    )

    # Timeouts (seconds)
    orchestrator_timeout: int = Field(
        default=ORCHESTRATOR_TIMEOUT,
        description="Timeout for orchestrator API calls",
    )
    curator_timeout: int = Field(
        default=CURATOR_TIMEOUT,
        description="Timeout for curator API calls",
    )
    scout_timeout: int = Field(
        default=SCOUT_TIMEOUT,
        description="Timeout for scout agents (45 min default)",
    )
    extraction_timeout: int = Field(
        default=EXTRACTION_TIMEOUT,
        description="Timeout for article extraction",
    )
    openai_client_timeout: int = Field(
        default=OPENAI_CLIENT_TIMEOUT,
        description="OpenAI client timeout for deep research",
    )

    # SSL verification
    verify_ssl: bool = Field(
        default=True,
        description="Verify SSL certificates (set to False for corporate proxies)",
    )
    ssl_cert_path: Optional[str] = Field(
        default=None,
        description="Path to custom SSL certificate bundle (e.g., corporate proxy certs)",
    )

    # Derived paths (computed properties)
    @property
    def preferences_path(self) -> Path:
        """Path to Preferences.md file."""
        return self.kepler_home / "Preferences.md"

    @property
    def saved_articles_path(self) -> Path:
        """Path to SavedArticles.md file."""
        return self.kepler_home / "SavedArticles.md"

    @property
    def schedule_path(self) -> Path:
        """Path to schedule.json file."""
        return self.kepler_home / "schedule.json"

    @property
    def templates_dir(self) -> Path:
        """Path to templates directory."""
        return self.kepler_home / "templates"

    @property
    def scouts_dir(self) -> Path:
        """Path to scouts directory."""
        return self.kepler_home / "scouts"

    @property
    def runs_dir(self) -> Path:
        """Path to runs directory."""
        return self.kepler_home / "runs"

    @property
    def env_path(self) -> Path:
        """Path to .env file."""
        return self.kepler_home / ".env"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance.

    This function caches the settings to avoid re-reading
    environment variables on every access.
    """
    return Settings()


def reload_settings() -> Settings:
    """Force reload of settings (clears cache)."""
    get_settings.cache_clear()
    return get_settings()
