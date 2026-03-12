"""Application configuration via Pydantic Settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Type-safe configuration loaded from environment variables.

    All variables use the HACKERAGENT_ prefix except LLM API keys,
    which LiteLLM reads directly (e.g., ANTHROPIC_API_KEY).
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="HACKERAGENT_",
        case_sensitive=False,
    )

    # Database (async driver for application runtime)
    database_url: str = (
        "postgresql+asyncpg://postgres:postgres@localhost:5432/hackeragent"
    )
    # Database (sync driver for Alembic migrations and langgraph-checkpoint-postgres)
    database_url_sync: str = (
        "postgresql+psycopg://postgres:postgres@localhost:5432/hackeragent"
    )

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # LLM
    llm_default_model: str = "anthropic/claude-sonnet-4-20250514"

    # Scraper
    scrape_interval_hours: int = 6
    snapshot_dir: str = "data/snapshots"
    min_pipeline_lead_time_hours: int = 48

    # Application
    debug: bool = False
    log_format: str = "console"  # "json" for production, "console" for development
    environment: str = "development"


settings = Settings()
