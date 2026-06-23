import pytest

from app.core.database import get_public_schema_session, set_tenant_schema


@pytest.mark.asyncio
async def test_set_tenant_schema_validates_format():
    with pytest.raises(ValueError, match="Invalid tenant schema"):
        set_tenant_schema("'; DROP TABLE users;--")


@pytest.mark.asyncio
async def test_set_tenant_schema_accepts_valid():
    schema = set_tenant_schema("tenant_abc123")
    assert schema == "tenant_abc123"


@pytest.mark.asyncio
async def test_set_tenant_schema_rejects_no_prefix():
    with pytest.raises(ValueError, match="Invalid tenant schema"):
        set_tenant_schema("abc123")
