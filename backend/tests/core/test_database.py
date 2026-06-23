import pytest

from app.core.database import (
    get_tenant_schema,
    set_tenant_schema,
    tenant_schema_context,
)


def test_set_tenant_schema_validates_format():
    with pytest.raises(ValueError, match="Invalid tenant schema"):
        set_tenant_schema("'; DROP TABLE users;--")


def test_set_tenant_schema_accepts_valid():
    schema = set_tenant_schema("tenant_abc123")
    assert schema == "tenant_abc123"


def test_set_tenant_schema_rejects_no_prefix():
    with pytest.raises(ValueError, match="Invalid tenant schema"):
        set_tenant_schema("abc123")


def test_set_tenant_schema_rejects_suffix_too_short():
    # regex requires 6+ chars after tenant_
    with pytest.raises(ValueError, match="Invalid tenant schema"):
        set_tenant_schema("tenant_ab")  # only 2-char suffix


def test_set_tenant_schema_accepts_max_length_suffix():
    # 32-char suffix is the maximum
    schema = set_tenant_schema("tenant_" + "a" * 32)
    assert schema == "tenant_" + "a" * 32


def test_set_tenant_schema_rejects_suffix_too_long():
    # 33-char suffix exceeds the maximum
    with pytest.raises(ValueError, match="Invalid tenant schema"):
        set_tenant_schema("tenant_" + "a" * 33)


def test_set_tenant_schema_rejects_uppercase():
    with pytest.raises(ValueError, match="Invalid tenant schema"):
        set_tenant_schema("tenant_ABC123")


def test_get_tenant_schema_returns_set_value():
    set_tenant_schema("tenant_abc123")
    assert get_tenant_schema() == "tenant_abc123"


def test_tenant_schema_context_resets_after_exit():
    """tenant_schema_context restores prior value on exit."""
    set_tenant_schema("tenant_outer1")
    with tenant_schema_context("tenant_inner1"):
        assert get_tenant_schema() == "tenant_inner1"
    assert get_tenant_schema() == "tenant_outer1"


def test_tenant_schema_context_resets_on_exception():
    """tenant_schema_context restores prior value even when an exception is raised."""
    set_tenant_schema("tenant_outer2")
    try:
        with tenant_schema_context("tenant_inner2"):
            raise RuntimeError("boom")
    except RuntimeError:
        pass
    assert get_tenant_schema() == "tenant_outer2"
