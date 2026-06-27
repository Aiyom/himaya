import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from app.modules.auth.service import (
    create_password_reset_token,
    reset_password_with_token,
    change_password,
    RESET_TOKEN_TTL,
)
from app.core.exceptions import AuthenticationError


class FakeRedis:
    def __init__(self):
        self._store: dict[str, str] = {}

    async def setex(self, key, ttl, value):
        self._store[key] = value

    async def get(self, key):
        return self._store.get(key)

    async def delete(self, key):
        self._store.pop(key, None)


def _make_user(user_id="550e8400-e29b-41d4-a716-446655440000"):
    user = MagicMock()
    user.id = user_id
    user.email = "test@example.com"
    user.is_active = True
    user.password_hash = "$argon2id$v=19$m=65536,t=3,p=4$hash"
    user.failed_login_attempts = 0
    user.locked_until = None
    return user


@pytest.mark.asyncio
async def test_create_reset_token_returns_token_for_existing_user():
    user = _make_user()
    session = AsyncMock()
    result_mock = MagicMock()
    result_mock.scalar_one_or_none.return_value = user
    session.execute.return_value = result_mock

    fake_redis = FakeRedis()
    with patch("app.modules.auth.service.get_redis", return_value=fake_redis):
        token = await create_password_reset_token(session, "test@example.com")

    assert token is not None
    assert len(token) > 20
    assert f"pw_reset:{token}" in fake_redis._store


@pytest.mark.asyncio
async def test_create_reset_token_returns_none_for_unknown_email():
    session = AsyncMock()
    result_mock = MagicMock()
    result_mock.scalar_one_or_none.return_value = None
    session.execute.return_value = result_mock

    fake_redis = FakeRedis()
    with patch("app.modules.auth.service.get_redis", return_value=fake_redis):
        token = await create_password_reset_token(session, "unknown@example.com")

    assert token is None
    assert len(fake_redis._store) == 0


@pytest.mark.asyncio
async def test_reset_password_with_valid_token():
    user = _make_user()
    session = AsyncMock()
    result_mock = MagicMock()
    result_mock.scalar_one_or_none.return_value = user
    session.execute.return_value = result_mock

    fake_redis = FakeRedis()
    await fake_redis.setex(f"pw_reset:valid-token", RESET_TOKEN_TTL, str(user.id))

    with patch("app.modules.auth.service.get_redis", return_value=fake_redis):
        await reset_password_with_token(session, "valid-token", "new-secure-password-123")

    assert user.password_hash != "$argon2id$v=19$m=65536,t=3,p=4$hash"
    assert user.failed_login_attempts == 0
    assert "pw_reset:valid-token" not in fake_redis._store


@pytest.mark.asyncio
async def test_reset_password_with_expired_token():
    session = AsyncMock()
    fake_redis = FakeRedis()

    with patch("app.modules.auth.service.get_redis", return_value=fake_redis):
        with pytest.raises(AuthenticationError, match="Invalid or expired reset token"):
            await reset_password_with_token(session, "expired-token", "new-secure-password-123")


@pytest.mark.asyncio
async def test_reset_password_rejects_weak_password():
    fake_redis = FakeRedis()
    await fake_redis.setex("pw_reset:tok", RESET_TOKEN_TTL, "550e8400-e29b-41d4-a716-446655440000")
    session = AsyncMock()

    with patch("app.modules.auth.service.get_redis", return_value=fake_redis):
        with pytest.raises(ValueError, match="at least 12"):
            await reset_password_with_token(session, "tok", "short")


@pytest.mark.asyncio
async def test_change_password_with_correct_current():
    from app.core.security import hash_password

    user = _make_user()
    user.password_hash = hash_password("old-password-secure")
    session = AsyncMock()
    result_mock = MagicMock()
    result_mock.scalar_one_or_none.return_value = user
    session.execute.return_value = result_mock

    await change_password(session, str(user.id), "old-password-secure", "new-password-secure")
    assert user.password_hash != hash_password("old-password-secure")


@pytest.mark.asyncio
async def test_change_password_rejects_wrong_current():
    from app.core.security import hash_password

    user = _make_user()
    user.password_hash = hash_password("old-password-secure")
    session = AsyncMock()
    result_mock = MagicMock()
    result_mock.scalar_one_or_none.return_value = user
    session.execute.return_value = result_mock

    with pytest.raises(AuthenticationError, match="Current password is incorrect"):
        await change_password(session, str(user.id), "wrong-password-123", "new-password-secure")
