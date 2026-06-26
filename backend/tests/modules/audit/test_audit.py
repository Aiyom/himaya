from app.modules.audit.service import build_audit_entry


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
