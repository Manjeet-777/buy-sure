"""Application configuration loaded exclusively from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_ENV_PATH = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    """Backend settings for BuySure modular monolith."""

    model_config = SettingsConfigDict(
        env_file=(".env", str(ROOT_ENV_PATH)),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "BuySure Product Intelligence API"
    app_version: str = "0.1.0"
    app_env: str = "development"
    app_debug: bool = False
    log_level: str = "INFO"

    # Comma-separated or JSON list of allowed frontend origins
    cors_origins: List[str] = Field(default_factory=lambda: ["http://localhost:3000"])

    # Database: PostgreSQL in production (postgresql+psycopg://...), SQLite allowed for local dev/tests
    database_url: str = "sqlite:///./buysure_dev.db"

    # Outbound HTTP safety
    request_timeout_seconds: float = 10.0

    # Flipkart Affiliate API
    flipkart_affiliate_id: str = ""
    flipkart_affiliate_token: str = ""
    flipkart_api_base_url: str = "https://affiliate-api.flipkart.net"

    # Amazon India Creators API (OAuth 2.0)
    amazon_credential_id: str = ""
    amazon_credential_secret: str = ""
    amazon_credential_version: str = ""
    amazon_partner_tag: str = ""
    amazon_marketplace_host: str = "www.amazon.in"

    # Disabled future providers (Milestone 2+)
    buyhatke_enabled: bool = False
    youtube_api_key: str = ""

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: object) -> List[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        if isinstance(value, list):
            return [str(origin).strip() for origin in value if str(origin).strip()]
        return ["http://localhost:3000"]

    @property
    def flipkart_configured(self) -> bool:
        return bool(self.flipkart_affiliate_id.strip() and self.flipkart_affiliate_token.strip())

    @property
    def amazon_configured(self) -> bool:
        return bool(
            self.amazon_credential_id.strip()
            and self.amazon_credential_secret.strip()
            and self.amazon_credential_version.strip()
            and self.amazon_partner_tag.strip()
        )


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
