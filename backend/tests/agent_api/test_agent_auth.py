import hashlib
import hmac
import json
import pytest
import uuid
from types import SimpleNamespace
from httpx import ASGITransport, AsyncClient

from app.agent_api.auth import create_agent_jwt, decode_agent_jwt, generate_agent_api_key
from app.agent_api.router import _audit_alert_payload
from app.agent_api.schemas import AuditFindingPayload

FAKE_AGENT_ID = uuid.UUID("12345678-1234-1234-1234-123456789abc")

def test_generate_api_key():
    key = generate_agent_api_key()
    assert len(key) == 64

def test_create_and_decode_agent_jwt(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@localhost/test")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("JWT_SECRET_KEY", "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2")
    monkeypatch.setenv("AGENT_JWT_SECRET_KEY", "f0e1d2c3b4a5f6e7d8c9b0a1f2e3d4c5b6a7f8e9d0c1b2a3f4e5d6c7b8a9f0e1")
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
    monkeypatch.setenv("JWT_SECRET_KEY", "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2")
    monkeypatch.setenv("AGENT_JWT_SECRET_KEY", "f0e1d2c3b4a5f6e7d8c9b0a1f2e3d4c5b6a7f8e9d0c1b2a3f4e5d6c7b8a9f0e1")
    from app.core.config import get_settings
    get_settings.cache_clear()
    from app.core.security import create_access_token
    user_token = create_access_token(user_id="user-123", tenant_schema="tenant_abc123def456", role="admin")
    with pytest.raises(ValueError, match="Invalid agent token"):
        decode_agent_jwt(user_token)


def test_audit_alert_payload_uses_agent_finding_fields():
    finding = AuditFindingPayload(
        auditor="access",
        check_name="Public role has excessive grants",
        status="fail",
        severity="high",
        detail="PUBLIC role can read sensitive tables",
        evidence={"table": "customers"},
        controls=["PDPL-SEC-1"],
    )
    assert _audit_alert_payload(finding) == {
        "alert_title": "Public role has excessive grants",
        "description": "PUBLIC role can read sensitive tables",
        "severity": "high",
        "category": "access",
    }


@pytest.fixture
async def agent_client(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@localhost/test")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("JWT_SECRET_KEY", "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2")
    monkeypatch.setenv("AGENT_JWT_SECRET_KEY", "f0e1d2c3b4a5f6e7d8c9b0a1f2e3d4c5b6a7f8e9d0c1b2a3f4e5d6c7b8a9f0e1")
    monkeypatch.setenv("ENVIRONMENT", "development")

    from app.core.config import get_settings

    get_settings.cache_clear()

    fake_agent_key = SimpleNamespace(
        id=FAKE_AGENT_ID,
        last_used_at=None,
        is_active=True,
        key_hash=hashlib.sha256(b"test-agent-key").hexdigest(),
    )

    class FakeScalars:
        def __init__(self, items=None):
            self._items = items or []

        def all(self):
            return self._items

    class FakeResult:
        def __init__(self, row):
            self.row = row

        def one_or_none(self):
            return self.row

        def scalar_one_or_none(self):
            if isinstance(self.row, tuple):
                return self.row[0]
            return self.row

        def scalars(self):
            return FakeScalars()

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
            tenant = SimpleNamespace(schema_name="tenant_abc123def456", id=uuid.uuid4())
            return FakeResult((fake_agent_key, tenant))

        def scalars(self):
            return FakeScalars([])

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
        agent_id=str(FAKE_AGENT_ID),
        tenant_schema="tenant_abc123def456",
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
    assert body["data"]["agent_id"] == str(FAKE_AGENT_ID)
    assert body["data"]["findings_count"] == 1


@pytest.mark.asyncio
async def test_submit_scan_report_rejects_invalid_signature(agent_client: AsyncClient):
    token = create_agent_jwt(
        agent_id=str(FAKE_AGENT_ID),
        tenant_schema="tenant_abc123def456",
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
