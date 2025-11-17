from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any, Literal, Sequence

from pydantic import Field, FieldValidationInfo, PostgresDsn, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central application configuration loaded from the environment."""

    env: Literal["local", "test", "staging", "production"] = "local"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    project_name: str = "Real Analytics Backend"
    docs_url: str | None = "/docs"
    openapi_url: str = "/openapi.json"

    database_url: PostgresDsn = Field(
        default="postgresql+psycopg://analytics:analytics@localhost:5432/analytics",
        validation_alias="DATABASE_URL",
    )
    sqlalchemy_echo: bool = False
    database_pool_size: int = 10
    database_max_overflow: int = 10

    redis_url: str = Field(
        default="redis://localhost:6379/0",
        validation_alias="REDIS_URL",
    )
    cache_default_ttl_seconds: int = 600

    celery_broker_url: str = Field(
        default="redis://localhost:6379/1",
        validation_alias="CELERY_BROKER_URL",
    )
    celery_result_backend: str = Field(
        default="redis://localhost:6379/2",
        validation_alias="CELERY_RESULT_BACKEND",
    )
    worker_concurrency: int = 2

    log_level: str = "INFO"
    enable_metrics: bool = True
    enable_tracing: bool = False
    allowed_origins: Sequence[str] = ["*"]

    cache_namespace: str = "analytics"
    default_page_size: int = 25
    max_page_size: int = 200

    healthcheck_dataset_id: str | None = None

    model_config = SettingsConfigDict(
        env_file=(".env", ".env.local"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def base_dir(self) -> Path:
        return Path(__file__).resolve().parents[2]

    def pagination_bounds(self, page_size: int | None) -> int:
        if not page_size:
            return self.default_page_size
        return min(page_size, self.max_page_size)

    def database_engine_options(self) -> dict[str, Any]:
        return {
            "pool_size": self.database_pool_size,
            "max_overflow": self.database_max_overflow,
            "echo": self.sqlalchemy_echo,
        }

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def parse_origins(cls, value: Any) -> Sequence[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin]
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()

