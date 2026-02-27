"""
Guardian Agent - Configuration Module
Centralized settings management using pydantic-settings.
"""

from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── App ──────────────────────────────────────────
    app_name: str = "GuardianAgent"
    app_env: str = "development"
    debug: bool = True
    secret_key: str = "change-me-in-production"
    api_v1_prefix: str = "/api/v1"

    # ── PostgreSQL ───────────────────────────────────
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_user: str = "acr_user"
    postgres_password: str = "acr_secret_password"
    postgres_db: str = "agent_control_room"
    database_url: str = "postgresql+asyncpg://acr_user:acr_secret_password@localhost:5432/agent_control_room"
    database_url_sync: str = "postgresql+psycopg2://acr_user:acr_secret_password@localhost:5432/agent_control_room"

    # ── Redis / Celery ───────────────────────────────
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    # ── OpenTelemetry ────────────────────────────────
    otel_service_name: str = "guardian-agent"
    otel_exporter_otlp_endpoint: str = "http://localhost:4317"

    # ── JWT Auth ─────────────────────────────────────
    jwt_secret_key: str = "change-me-jwt-secret-key"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 30

    # ── Frontend ─────────────────────────────────────
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:8000"]

    # ── GCP ──────────────────────────────────────────
    gcp_project_id: Optional[str] = None
    gcp_region: str = "us-central1"

    # ── LLM Risk Scoring ─────────────────────────────
    openai_api_key: Optional[str] = None
    risk_scoring_model: str = "gpt-4"
    risk_scoring_enabled: bool = True

    # ── Guardian Agent ───────────────────────────────
    guardian_auto_rewrite_enabled: bool = True
    guardian_rewrite_recheck_interval: int = 100
    guardian_approval_expiry_hours: int = 24
    guardian_stream_max_len: int = 10000


@lru_cache
def get_settings() -> Settings:
    """Return cached settings singleton."""
    return Settings()
