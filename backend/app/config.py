from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings, read from environment variables or a .env file."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Furniture Store API"
    # SQLite by default so local development never touches a live database.
    database_url: str = "sqlite:///./furniture.db"
    # "development" or "production". Production turns on extra safety checks at start-up.
    environment: str = "development"
    # Limits login, register and password-reset attempts. Switch off only for debugging.
    rate_limit_enabled: bool = True
    # Set true behind a trusted proxy such as Railway, so limits use each visitor's real IP address.
    trust_proxy_headers: bool = False
    # Set to false in production to hide /docs, /redoc and /openapi.json.
    enable_docs: bool = True
    # Required: no default on purpose, so a missing secret fails loudly.
    secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    # Comma-separated list of allowed browser origins (your React dev server, later your live domain).
    # Stripe. Use sk_test_... keys in development and sk_live_... only in production.
    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""
    # Cloudinary (product image hosting).
    cloudinary_cloud_name: str = ""
    cloudinary_api_key: str = ""
    cloudinary_api_secret: str = ""
    # Email, sent through Resend (resend.com). Without a key, emails are only printed to the server log.
    resend_api_key: str = ""
    # Until you verify your own domain with Resend, this test sender only delivers to your own address.
    email_from: str = "Furniture Shop <onboarding@resend.dev>"
    password_reset_expire_minutes: int = 30
    # Where Stripe sends the customer back to (your React app).
    frontend_url: str = "http://localhost:5173"
    # Unpaid orders are cancelled and their stock released after this many minutes (Stripe minimum is 30).
    checkout_expiry_minutes: int = 30
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


def check_production_settings(settings: Settings) -> None:
    """Refuse to start in production with unsafe settings, and shout about risky ones."""
    if settings.environment.lower() != "production":
        return
    problems = []
    if len(settings.secret_key) < 32 or "replace-me" in settings.secret_key.lower():
        problems.append("SECRET_KEY must be a long random string (at least 32 characters)")
    if settings.database_url.startswith("sqlite"):
        problems.append("DATABASE_URL must point to PostgreSQL, not SQLite")
    if "localhost" in settings.frontend_url or "127.0.0.1" in settings.frontend_url:
        problems.append("FRONTEND_URL must be your real website address")
    if problems:
        raise RuntimeError("Unsafe production configuration:\n- " + "\n- ".join(problems))

    import logging

    log = logging.getLogger(__name__)
    if settings.enable_docs:
        log.warning("ENABLE_DOCS is true in production: /docs is public")
    if not settings.trust_proxy_headers:
        log.warning("TRUST_PROXY_HEADERS is false: behind Railway every visitor looks like one IP to the rate limiter")
    if any("localhost" in o or "127.0.0.1" in o for o in settings.cors_origin_list):
        log.warning("CORS_ORIGINS still allows localhost")
