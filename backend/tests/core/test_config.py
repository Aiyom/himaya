import os

import pytest


def test_config_loads_from_env(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@localhost/test")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-min-32-chars-long-enough")
    monkeypatch.setenv("AGENT_JWT_SECRET_KEY", "agent-secret-key-min-32-chars-long")
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:5173")

    from app.core.config import Settings
    settings = Settings()

    assert settings.DATABASE_URL == "postgresql+asyncpg://u:p@localhost/test"
    assert settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES == 15
    assert settings.CORS_ALLOWED_ORIGINS == ["http://localhost:3000", "http://localhost:5173"]


def test_config_rejects_weak_jwt_secret(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@localhost/test")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("JWT_SECRET_KEY", "short")
    monkeypatch.setenv("AGENT_JWT_SECRET_KEY", "agent-secret-key-min-32-chars-long")

    from app.core.config import Settings
    with pytest.raises(ValueError, match="at least 32 characters"):
        Settings()
