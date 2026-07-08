from functools import lru_cache
from typing import Any

from pydantic import field_validator
from pydantic_settings import BaseSettings, EnvSettingsSource


class _CommaSplitEnvSource(EnvSettingsSource):
    """EnvSettingsSource that parses comma-separated strings into lists."""

    def prepare_field_value(self, field_name: str, field: Any, value: Any, value_is_complex: bool) -> Any:
        # For list fields, if the value is a plain string (not JSON), split on commas.
        annotation = self.settings_cls.model_fields[field_name].annotation
        if value is not None and isinstance(value, str) and annotation is not None:
            origin = getattr(annotation, "__origin__", None)
            if origin is list:
                # Try JSON first; fall back to comma-split.
                import json

                try:
                    return json.loads(value)
                except (ValueError, TypeError):
                    return [item.strip() for item in value.split(",") if item.strip()]
        return super().prepare_field_value(field_name, field, value, value_is_complex)


class Settings(BaseSettings):
    DATABASE_URL: str
    DATABASE_POOL_SIZE: int = 5

    REDIS_URL: str

    JWT_SECRET_KEY: str
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    JWT_ALGORITHM: str = "HS256"

    AGENT_JWT_SECRET_KEY: str
    DATA_ENCRYPTION_KEY: str
    AGENT_MAX_PAYLOAD_BYTES: int = 5 * 1024 * 1024

    CORS_ALLOWED_ORIGINS: list[str] = []

    VLLM_BASE_URL: str = "http://localhost:8001/v1"
    VLLM_MODEL: str = "inception-mbzuai/jais-13b-chat"
    VLLM_TIMEOUT: int = 120

    ENVIRONMENT: str = "production"
    DEBUG: bool = False

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls,
        init_settings,
        env_settings,
        dotenv_settings,
        file_secret_settings,
    ):
        # Replace the default env source with our comma-aware version.
        return (
            init_settings,
            _CommaSplitEnvSource(settings_cls),
            dotenv_settings,
            file_secret_settings,
        )

    @field_validator("JWT_SECRET_KEY", "AGENT_JWT_SECRET_KEY", "DATA_ENCRYPTION_KEY")
    @classmethod
    def validate_secret_strength(cls, v: str) -> str:
        if len(v) < 32:
            raise ValueError("Secret key must be at least 32 characters")
        lower = v.lower()
        if any(word in lower for word in ("dev", "change", "example", "secret", "default", "test")):
            raise ValueError("Secret looks insecure; use a random 32+ character value")
        return v

    @field_validator("AGENT_MAX_PAYLOAD_BYTES")
    @classmethod
    def validate_agent_payload_limit(cls, value: int) -> int:
        if not 1024 <= value <= 50 * 1024 * 1024:
            raise ValueError("AGENT_MAX_PAYLOAD_BYTES must be between 1 KiB and 50 MiB")
        return value

    @property
    def is_dev(self) -> bool:
        return self.ENVIRONMENT == "development"


@lru_cache
def get_settings() -> Settings:
    return Settings()
