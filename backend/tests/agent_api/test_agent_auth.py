import hashlib
import hmac
import json
import pytest
import uuid
from types import SimpleNamespace
from httpx import ASGITransport, AsyncClient

from app.agent_api.auth import create_agent_jwt, decode_agent_jwt, generate_agent_api_key

def test_generate_api_key():
    key = generate_agent_api_key()
    assert len(key) == 64

def test_create_and_decode_agent_jwt(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@localhost/test")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-that-is-at-least-32-chars")
    monkeypatch.setenv("AGENT_JWT_SECRET_KEY", "agent-secret-key-that-is-at-least-32-chars")
    from app.core.config import get_settings
    get_settings.cache_clear()
    token = create_agent_jwt(agent_id="agent-001", tenant_schema="tenant_abc123def456")
    payload = decode_agent_jwt(token)
    assert payload["sub"] == "agent-001"
    assert payload["tenant"] == "tenant_abc123def456"
    assert payload["type"] == "agent"

def test_decode_agent_jwt_rejects_user_token(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@localhost/test")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-that-is-at-least-32-chars")
    monkeypatch.setenv("AGENT_JWT_SECRET_KEY", "agent-secret-key-that-is-at-least-32-chars")
    from app.core.config import get_settings
    get_settings.cache_clear()
    from app.core.security import create_access_token
    user_token = create_access_token(user_id="user-123", tenant_schema="tenant_abc123def456", role="admin")
    with pytest.raises(ValueError, match="Invalid agent token"):
        decode_agent_jwt(user_token)


@pytest.fixture
async def agent_client(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@localhost/test")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-that-is-at-least-32-chars")
    monkeypatch.setenv("AGENT_JWT_SECRET_KEY", "agent-secret-key-that-is-at-least-32-chars")
    monkeypatch.setenv("ENVIRONMENT", "development")

    from app.core.config import get_settings

    get_settings.cache_clear()

    class FakeResult:
        def __init__(self, row):
            self.row = row

        def one_or_none(self):
            return self.row

    class FakeSession:
        def __init__(self):
            self.added = []

        def add(self, item):
            self.added.append(item)

        async def flush(self):
            for item in self.added:
                if getattr(item, "id", None) is None:
                    item.id = uuid.uuid4()

        async def execute(self, statement):
            agent_key = SimpleNamespace(
                id=uuid.uuid4(),
                last_used_at=None,
                key_hash=hashlib.sha256(b"test-agent-key").hexdigest(),
            )
            tenant = SimpleNamespace(schema_name="tenant_abc123def456")
            return FakeResult((agent_key, tenant))

        async def commit(self):
            return None

        async def rollback(self):
            return None

    async def override_session():
        yield FakeSession()

    from app.core.database import get_public_schema_session
    from app.main import create_app

    app = create_app()
    app.dependency_overrides[get_public_schema_session] = override_session
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_exchange_token_returns_agent_jwt(agent_client: AsyncClient):
    resp = await agent_client.post("/agent-api/v1/token", json={"api_key": generate_agent_api_key()})
    assert resp.status_code == 200
    body = resp.json()
    assert body["data"]["access_token"]
    assert body["data"]["token_type"] == "bearer"
    assert body["data"]["expires_in"] == 900


@pytest.mark.asyncio
async def test_submit_scan_report_requires_agent_token(agent_client: AsyncClient):
    resp = await agent_client.post(
        "/agent-api/v1/scans",
        json={
            "agent_id": "agent-001",
            "scan_id": "scan-001",
            "source_type": "postgresql",
            "source_name": "clinic-db",
            "findings": [],
            "hmac_signature": "signature",
        },
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_submit_scan_report_accepts_agent_token(agent_client: AsyncClient):
    signing_key_hash = hashlib.sha256(b"test-agent-key").hexdigest()
    token = create_agent_jwt(
        agent_id="agent-001",
        tenant_schema="tenant_abc123def456",
        signing_key_hash=signing_key_hash,
    )
    payload = json.dumps(
        {
            "agent_id": "spoofed-agent",
            "scan_id": "scan-001",
            "source_type": "postgresql",
            "source_name": "clinic-db",
            "findings": [
                {
                    "table_name": "patients",
                    "column_name": "national_id",
                    "pii_type": "saudi_national_id",
                    "count": 42,
                    "nca_level": 3,
                    "sample_detected": True,
                }
            ],
            "hmac_signature": "",
        },
        separators=(",", ":"),
    )
    signature = hmac.new(
        signing_key_hash.encode(),
        payload.encode(),
        hashlib.sha256,
    ).hexdigest()
    resp = await agent_client.post(
        "/agent-api/v1/scans",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "X-Himaya-Signature": signature,
        },
        content=payload,
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["data"]["message"] == "Scan report accepted"
    assert body["data"]["agent_id"] == "agent-001"
    assert body["data"]["findings_count"] == 1


@pytest.mark.asyncio
async def test_submit_scan_report_rejects_invalid_signature(agent_client: AsyncClient):
    signing_key_hash = hashlib.sha256(b"test-agent-key").hexdigest()
    token = create_agent_jwt(
        agent_id="agent-001",
        tenant_schema="tenant_abc123def456",
        signing_key_hash=signing_key_hash,
    )
    resp = await agent_client.post(
        "/agent-api/v1/scans",
        headers={
            "Authorization": f"Bearer {token}",
            "X-Himaya-Signature": "0" * 64,
        },
        json={
            "agent_id": "agent-001",
            "scan_id": "scan-invalid",
            "source_type": "postgresql",
            "source_name": "clinic-db",
            "findings": [],
        },
    )
    assert resp.status_code == 401
