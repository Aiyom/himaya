import uuid

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tenants.models import Tenant


async def create_tenant(session: AsyncSession, name: str) -> Tenant:
    short_id = uuid.uuid4().hex[:12]
    schema_name = f"tenant_{short_id}"

    tenant = Tenant(name=name, schema_name=schema_name)
    session.add(tenant)
    await session.flush()

    await session.execute(text(f"CREATE SCHEMA IF NOT EXISTS {schema_name}"))

    return tenant
