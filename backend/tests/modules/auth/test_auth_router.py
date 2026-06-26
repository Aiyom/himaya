import uuid
from types import SimpleNamespace

import pytest
from httpx import ASGITransport, AsyncClient


@pytest.fixture
async def auth_client(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@localhost/test")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-that-is-at-least-32-chars")
    monkeypatch.setenv("AGENT_JWT_SECRET_KEY", "agent-secret-key-that-is-at-least-32-chars")
    monkeypatch.setenv("ENVIRONMENT", "development")

    from app.core.config import get_settings

    get_settings.cache_clear()

    class FakeSession:
        async def commit(self):
            return None

        async def rollback(self):
            return None

    fake_session = FakeSession()
    fake_tenant_id = uuid.uuid4()
    fake_tenant = SimpleNamespace(id=fake_tenant_id, schema_name="tenant_abc123def456")
    fake_user = SimpleNamespace(
        id=uuid.uuid4(),
        email="test@example.com",
        full_name="Test User",
        role="member",
        tenant_id=fake_tenant_id,
        mfa_enabled=False,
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

    app = create_app()
    app.dependency_overrides[get_public_schema_session] = override_session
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
        user_id="user-123",
        tenant_schema="tenant_abc123def456",
        role="admin",
    )
    resp = await auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["data"]["user_id"] == "user-123"
    assert resp.json()["data"]["role"] == "admin"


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
