"""Application settings, loaded from environment variables (or a .env file)."""

from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Smart IT Asset & Subscription Management API"
    app_env: str = Field(default="development", alias="APP_ENV")

    # e.g. postgresql+psycopg://postgres:postgres@localhost:5432/it_asset_db
    database_url: str = Field(alias="DATABASE_URL")
    db_echo: bool = Field(default=False, alias="DB_ECHO")

    # Comma-separated list of allowed origins for the frontend.
    cors_origins: str = Field(default="http://localhost:5173", alias="CORS_ORIGINS")

    # All "today"-based calculations use this zone (brief: IST).
    app_timezone: str = Field(default="Asia/Kolkata", alias="APP_TIMEZONE")

    # Window (days) used for "upcoming renewal" / "warranty expiring" alerts.
    alert_window_days: int = Field(default=30, alias="ALERT_WINDOW_DAYS")

    @field_validator("database_url")
    @classmethod
    def normalise_driver(cls, value: str) -> str:
        # Accept plain postgres:// URLs (Render, Neon, Heroku style) and pin psycopg v3.
        if value.startswith("postgres://"):
            value = "postgresql://" + value[len("postgres://"):]
        if value.startswith("postgresql://"):
            value = "postgresql+psycopg://" + value[len("postgresql://"):]
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
