import pytest

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_hash_and_verify_password():
    password = "correct-horse-battery-staple"
    hashed = hash_password(password)
    assert hashed != password
    assert verify_password(password, hashed) is True
    assert verify_password("wrong-password", hashed) is False


def test_hash_uses_argon2():
    hashed = hash_password("test-password-1234")
    assert hashed.startswith("$argon2id$")


def test_create_and_decode_access_token(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@localhost/test")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("JWT_SECRET_KEY", "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2")
    monkeypatch.setenv("AGENT_JWT_SECRET_KEY", "f0e1d2c3b4a5f6e7d8c9b0a1f2e3d4c5b6a7f8e9d0c1b2a3f4e5d6c7b8a9f0e1")

    from app.core.config import get_settings
    get_settings.cache_clear()

    token = create_access_token(
        user_id="user-123",
        tenant_schema="tenant_abc123def456",
        role="admin",
    )
    payload = decode_token(token)
    assert payload["sub"] == "user-123"
    assert payload["tenant"] == "tenant_abc123def456"
    assert payload["role"] == "admin"
    assert payload["type"] == "access"


def test_create_and_decode_refresh_token(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@localhost/test")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("JWT_SECRET_KEY", "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2")
    monkeypatch.setenv("AGENT_JWT_SECRET_KEY", "f0e1d2c3b4a5f6e7d8c9b0a1f2e3d4c5b6a7f8e9d0c1b2a3f4e5d6c7b8a9f0e1")

    from app.core.config import get_settings
    get_settings.cache_clear()

    token = create_refresh_token(user_id="user-456")
    payload = decode_token(token)
    assert payload["sub"] == "user-456"
    assert payload["type"] == "refresh"


def test_decode_invalid_token(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@localhost/test")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("JWT_SECRET_KEY", "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2")
    monkeypatch.setenv("AGENT_JWT_SECRET_KEY", "f0e1d2c3b4a5f6e7d8c9b0a1f2e3d4c5b6a7f8e9d0c1b2a3f4e5d6c7b8a9f0e1")

    from app.core.config import get_settings
    get_settings.cache_clear()

    with pytest.raises(ValueError, match="Invalid token"):
        decode_token("not-a-real-jwt-token")


def test_decode_expired_token_fails(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@localhost/test")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("JWT_SECRET_KEY", "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2")
    monkeypatch.setenv("AGENT_JWT_SECRET_KEY", "f0e1d2c3b4a5f6e7d8c9b0a1f2e3d4c5b6a7f8e9d0c1b2a3f4e5d6c7b8a9f0e1")

    from app.core.config import get_settings
    get_settings.cache_clear()

    token = create_access_token(
        user_id="user-789",
        tenant_schema="tenant_abc123def456",
        role="viewer",
        expires_minutes=-1,
    )
    with pytest.raises(ValueError, match="Invalid token"):
        decode_token(token)
