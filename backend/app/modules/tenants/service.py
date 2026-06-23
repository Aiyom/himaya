import uuid

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import TENANT_SCHEMA_RE
from app.modules.tenants.models import Tenant


async def create_tenant(session: AsyncSession, name: str) -> Tenant:
    short_id = uuid.uuid4().hex[:12]
    schema_name = f"tenant_{short_id}"

    # Structural safety guard: assert schema name is valid before any DDL.
    # uuid4().hex is always lowercase alphanumeric, so this will never fail in
    # practice, but the assertion ensures the invariant is explicit and verified
    # at the call site regardless of future refactors.
    assert TENANT_SCHEMA_RE.match(schema_name), f"Generated invalid schema name: {schema_name}"

    tenant = Tenant(name=name, schema_name=schema_name)
    session.add(tenant)
    await session.flush()

    await session.execute(text(f"CREATE SCHEMA IF NOT EXISTS {schema_name}"))

    return tenant
