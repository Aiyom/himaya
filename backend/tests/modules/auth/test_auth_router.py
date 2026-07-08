import uuid
from types import SimpleNamespace

import pytest
from fastapi import Response
from httpx import ASGITransport, AsyncClient

TEST_USER_ID = uuid.UUID("11111111-1111-4111-8111-111111111111")


@pytest.fixture
async def auth_client(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@localhost/test")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("JWT_SECRET_KEY", "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2")
    monkeypatch.setenv("AGENT_JWT_SECRET_KEY", "f0e1d2c3b4a5f6e7d8c9b0a1f2e3d4c5b6a7f8e9d0c1b2a3f4e5d6c7b8a9f0e1")
    monkeypatch.setenv("ENVIRONMENT", "development")

    from app.core.config import get_settings

    get_settings.cache_clear()

    class FakeResult:
        def one_or_none(self):
            return fake_user, fake_tenant

    class FakeSession:
        async def execute(self, statement):
            return FakeResult()

        async def commit(self):
            return None

        async def rollback(self):
            return None

    fake_session = FakeSession()
    fake_tenant_id = uuid.uuid4()
    fake_tenant = SimpleNamespace(id=fake_tenant_id, schema_name="tenant_abc123def456")
    fake_user = SimpleNamespace(
        id=TEST_USER_ID,
        email="test@example.com",
        full_name="Test User",
        role="member",
        tenant_id=fake_tenant_id,
        mfa_enabled=False,
        session_version=0,
    )

    async def override_session():
        yield fake_session

    async def fake_create_tenant(session, name):
        return fake_tenant

    async def fake_register_user(session, request, tenant_id):
        return fake_user

    from app.core.database import get_public_schema_session
    import app.modules.auth.router as auth_router_module

    monkeypatch.setattr(auth_router_module, "create_tenant", fake_create_tenant)
    monkeypatch.setattr(auth_router_module, "register_user", fake_register_user)

    from app.main import create_app
    from app.core.rate_limit import rate_limit_login, rate_limit_mfa

    app = create_app()
    app.dependency_overrides[get_public_schema_session] = override_session
    async def bypass_rate_limit():
        return None
    app.dependency_overrides[rate_limit_login] = bypass_rate_limit
    app.dependency_overrides[rate_limit_mfa] = bypass_rate_limit
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_register_returns_access_token_and_sets_refresh_cookie(auth_client: AsyncClient):
    resp = await auth_client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "password": "correct-horse-battery-staple",
            "full_name": "Test User",
            "company_name": "Test Company",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["data"]["access_token"]
    assert body["data"]["token_type"] == "bearer"
    assert body["data"]["tenant_schema"] == "tenant_abc123def456"
    assert body["data"]["user"]["email"] == "test@example.com"
    assert "himaya_refresh_token" in resp.cookies


@pytest.mark.asyncio
async def test_me_requires_auth(auth_client: AsyncClient):
    resp = await auth_client.get("/api/v1/auth/me")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_me_with_valid_token(auth_client: AsyncClient):
    from app.core.security import create_access_token

    token = create_access_token(
        user_id=str(TEST_USER_ID),
        tenant_schema="tenant_abc123def456",
        role="admin",
    )
    resp = await auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["data"]["user_id"] == str(TEST_USER_ID)
    assert resp.json()["data"]["role"] == "member"


@pytest.mark.asyncio
async def test_me_rejects_expired_token(auth_client: AsyncClient):
    from app.core.security import create_access_token

    token = create_access_token(
        user_id="user-123",
        tenant_schema="tenant_abc123def456",
        role="admin",
        expires_minutes=-1,
    )
    resp = await auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_login_returns_mfa_challenge_for_enabled_user(
    auth_client: AsyncClient,
    monkeypatch,
):
    import app.modules.auth.router as auth_router_module

    user = SimpleNamespace(
        id=uuid.uuid4(),
        tenant_id=uuid.uuid4(),
        mfa_enabled=True,
        mfa_secret="JBSWY3DPEHPK3PXP",
    )

    async def fake_authenticate(session, email, password):
        return user

    async def fake_get_tenant(session, tenant_id):
        return SimpleNamespace(schema_name="tenant_abc123def456")

    monkeypatch.setattr(auth_router_module, "authenticate_user", fake_authenticate)
    monkeypatch.setattr(auth_router_module, "_get_tenant_by_id", fake_get_tenant)

    response = await auth_client.post(
        "/api/v1/auth/login",
        json={"email": "test@example.com", "password": "correct-horse-battery-staple"},
    )

    assert response.status_code == 200
    assert response.json()["data"]["requires_mfa"] is True
    assert response.json()["data"]["mfa_token"]
    assert "access_token" not in response.json()["data"]


@pytest.mark.asyncio
async def test_verify_mfa_returns_tokens(monkeypatch):
    import app.modules.auth.router as auth_router_module
    from app.modules.auth.schemas import MFAVerifyRequest

    user = SimpleNamespace(
        id=uuid.uuid4(),
        email="test@example.com",
        full_name="Test User",
        role="member",
        tenant_id=uuid.uuid4(),
        mfa_enabled=True,
        mfa_secret="JBSWY3DPEHPK3PXP",
        locked_until=None,
        failed_login_attempts=0,
    )

    class FakeResult:
        def scalar_one_or_none(self):
            return user

    class FakeSession:
        async def execute(self, statement):
            return FakeResult()

        async def commit(self):
            return None

    async def fake_get_tenant(session, tenant_id):
        return SimpleNamespace(schema_name="tenant_abc123def456")

    monkeypatch.setattr(
        auth_router_module.jwt,
        "decode",
        lambda *args, **kwargs: {"sub": str(user.id), "type": "mfa"},
    )
    monkeypatch.setattr(auth_router_module, "verify_mfa_code", lambda secret, code: True)
    monkeypatch.setattr(auth_router_module, "_get_tenant_by_id", fake_get_tenant)
    monkeypatch.setattr(
        auth_router_module,
        "create_tokens_for_user",
        lambda current_user, tenant_schema: {
            "access_token": "access-token",
            "refresh_token": "refresh-token",
        },
    )

    result = await auth_router_module.verify_mfa(
        MFAVerifyRequest(code="123456", mfa_token="challenge"),
        Response(),
        FakeSession(),
    )

    assert result["data"]["access_token"] == "access-token"
    assert result["data"]["user"]["email"] == "test@example.com"
