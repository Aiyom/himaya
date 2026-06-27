import pytest
from unittest.mock import AsyncMock, MagicMock

from app.modules.audit.service import build_audit_entry, log_audit


@pytest.mark.asyncio
async def test_log_audit_adds_entry_to_session():
    session = AsyncMock()
    await log_audit(session, "user-1", "login", "user", "10.0.0.1")
    session.add.assert_called_once()
    entry = session.add.call_args[0][0]
    assert entry.user_id == "user-1"
    assert entry.action == "login"
    assert entry.resource_type == "user"
    assert entry.ip_address == "10.0.0.1"
    session.flush.assert_awaited_once()


@pytest.mark.asyncio
async def test_log_audit_strips_sensitive_from_details():
    session = AsyncMock()
    await log_audit(
        session, "user-1", "login", "user", "10.0.0.1",
        details={"password": "secret", "email": "a@b.com"},
    )
    entry = session.add.call_args[0][0]
    assert "password" not in entry.details
    assert entry.details["email"] == "a@b.com"


@pytest.mark.asyncio
async def test_log_audit_swallows_db_errors():
    session = AsyncMock()
    session.flush.side_effect = Exception("DB down")
    await log_audit(session, "user-1", "login", "user", "10.0.0.1")


def test_build_audit_entry():
    entry = build_audit_entry(
        user_id="user-123",
        action="user.login",
        resource_type="auth",
        ip_address="192.168.1.1",
    )
    assert entry["user_id"] == "user-123"
    assert entry["action"] == "user.login"
    assert entry["resource_type"] == "auth"
    assert entry["ip_address"] == "192.168.1.1"
    assert "timestamp" in entry


def test_build_audit_entry_strips_sensitive_details():
    entry = build_audit_entry(
        user_id="user-123",
        action="user.login",
        resource_type="auth",
        ip_address="10.0.0.1",
        details={"password": "secret123", "email": "test@test.com"},
    )
    assert "password" not in entry["details"]
    assert entry["details"]["email"] == "test@test.com"


def test_build_audit_entry_strips_nested_sensitive_details():
    entry = build_audit_entry(
        user_id="user-123",
        action="agent.token",
        resource_type="agent",
        ip_address="10.0.0.1",
        details={
            "request": {"api_key": "secret", "name": "clinic-agent"},
            "tokens": [{"token": "jwt", "type": "access"}],
        },
    )
    assert "api_key" not in entry["details"]["request"]
    assert entry["details"]["request"]["name"] == "clinic-agent"
    assert "token" not in entry["details"]["tokens"][0]
    assert entry["details"]["tokens"][0]["type"] == "access"
