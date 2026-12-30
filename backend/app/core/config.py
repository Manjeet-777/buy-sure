"""Application configuration loaded exclusively from environment variables."""

import json
from functools import lru_cache
from pathlib import Path
from typing import List
from urllib.parse import urlsplit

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

    # Outbound HTTP safety & limits
    request_timeout_seconds: float = Field(default=10.0, gt=0.0, le=60.0)
    max_request_body_bytes: int = Field(default=16384, ge=1024, le=1_048_576)

    # Rate limiting & caching
    rate_limit_enabled: bool = True
    rate_limit_requests_per_minute: int = Field(default=30, ge=1, le=10_000)
    outbound_rate_limit_per_minute: int = Field(default=20, ge=1, le=10_000)
    cache_ttl_seconds: int = Field(default=300, ge=0, le=86_400)
    youtube_cache_ttl_seconds: int = Field(default=86_400, ge=0, le=2_592_000)

    # Trusted API and CDN host allowlists (S5)
    trusted_api_hosts: List[str] = Field(
        default_factory=lambda: [
            "affiliate-api.flipkart.net",
            "api.amazon.co.uk",
            "creatorsapi.amazon",
            "www.googleapis.com",
        ]
    )
    trusted_image_cdn_hosts: List[str] = Field(
        default_factory=lambda: [
            "img.fkcdn.com",
            "rukminim1.flixcart.com",
            "rukminim2.flixcart.com",
            "rukminim3.flixcart.com",
            "m.media-amazon.com",
            "images-eu.ssl-images-amazon.com",
            "images-na.ssl-images-amazon.com",
        ]
    )

    # Flipkart Affiliate API
    flipkart_enabled: bool = False
    flipkart_affiliate_id: str = ""
    flipkart_affiliate_token: str = ""
    flipkart_api_base_url: str = "https://affiliate-api.flipkart.net"

    # Amazon India Creators API (OAuth 2.0, replaces deprecated PA-API 5.0)
    amazon_enabled: bool = False
    amazon_analysis_approved: bool = False
    amazon_associate_tag: str = ""
    amazon_creators_credential_id: str = ""
    amazon_creators_credential_secret: str = ""
    amazon_creators_version: str = ""
    # Legacy aliases kept for backward compatibility with earlier .env files
    amazon_credential_id: str = ""
    amazon_credential_secret: str = ""
    amazon_credential_version: str = ""
    amazon_partner_tag: str = ""
    amazon_marketplace_host: str = "www.amazon.in"
    amazon_token_endpoint: str = "https://api.amazon.co.uk/auth/o2/token"
    amazon_creators_api_base_url: str = "https://creatorsapi.amazon"

    # Optional future/companion providers
    buyhatke_enabled: bool = False
    youtube_api_key: str = ""
    youtube_api_base_url: str = "https://www.googleapis.com/youtube/v3"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: object) -> List[str]:
        if isinstance(value, str):
            trimmed = value.strip()
            if not trimmed:
                raise ValueError("CORS_ORIGINS cannot be empty.")
            if trimmed.startswith("["):
                try:
                    parsed = json.loads(trimmed)
                except json.JSONDecodeError as exc:
                    raise ValueError("CORS_ORIGINS JSON value is malformed.") from exc
                if not isinstance(parsed, list):
                    raise ValueError("CORS_ORIGINS JSON value must be a list of origin strings.")
                origins = [str(origin).strip() for origin in parsed if str(origin).strip()]
            else:
                origins = [origin.strip() for origin in trimmed.split(",") if origin.strip()]
        elif isinstance(value, list):
            origins = [str(origin).strip() for origin in value if str(origin).strip()]
        else:
            raise ValueError("CORS_ORIGINS must be a comma-separated string or JSON array.")

        if not origins:
            raise ValueError("CORS_ORIGINS must include at least one valid origin.")

        for origin in origins:
            if "*" in origin:
                raise ValueError(f"Wildcard CORS origin '{origin}' is not permitted.")
            parts = urlsplit(origin)
            if parts.scheme not in ("http", "https") or not parts.netloc or parts.path not in ("", "/"):
                raise ValueError(f"Invalid CORS origin '{origin}'. Expected scheme://host[:port].")
        return origins

    @property
    def effective_amazon_credential_id(self) -> str:
        return (self.amazon_creators_credential_id or self.amazon_credential_id).strip()

    @property
    def effective_amazon_credential_secret(self) -> str:
        return (self.amazon_creators_credential_secret or self.amazon_credential_secret).strip()

    @property
    def effective_amazon_credential_version(self) -> str:
        return (self.amazon_creators_version or self.amazon_credential_version).strip()

    @property
    def effective_amazon_associate_tag(self) -> str:
        return (self.amazon_associate_tag or self.amazon_partner_tag).strip()

    @property
    def flipkart_configured(self) -> bool:
        return bool(self.flipkart_affiliate_id.strip() and self.flipkart_affiliate_token.strip())

    @property
    def flipkart_ready(self) -> bool:
        return bool(self.flipkart_enabled and self.flipkart_configured)

    @property
    def amazon_configured(self) -> bool:
        return bool(
            self.effective_amazon_credential_id
            and self.effective_amazon_credential_secret
            and self.effective_amazon_credential_version
            and self.effective_amazon_associate_tag
        )

    @property
    def amazon_ready(self) -> bool:
        return bool(self.amazon_enabled and self.amazon_configured)


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
