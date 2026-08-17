"""Application configuration loaded from environment variables."""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central app settings. Nothing sensitive is hard-coded here -
    everything is read from the environment / .env file."""

    anthropic_api_key: str | None = None
    database_url: str = "sqlite:///./data/leadgenai.db"
    demo_mode: bool = True
    secret_key: str = "insecure-dev-secret-change-me"
    email_provider_enabled: bool = False

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def claude_configured(self) -> bool:
        return bool(self.anthropic_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings()
