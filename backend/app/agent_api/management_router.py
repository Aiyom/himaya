from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent_api.auth import generate_agent_api_key, hash_agent_api_key
from app.agent_api.models import AgentKey
from app.core.database import get_public_schema_session
from app.core.dependencies import get_current_user, require_role
from app.core.exceptions import NotFoundError
from app.core.responses import api_response
from app.modules.audit.service import log_audit
from app.modules.tenants.models import Tenant

router = APIRouter(
    prefix="/api/v1/agents",
    tags=["agents"],
    dependencies=[Depends(require_role("admin", "platform_admin"))],
)


async def _get_tenant_id(session: AsyncSession, tenant_schema: str):
    result = await session.execute(
        select(Tenant.id).where(Tenant.schema_name == tenant_schema, Tenant.is_active.is_(True))
    )
    tid = result.scalar_one_or_none()
    if tid is None:
        raise NotFoundError("Tenant not found")
    return tid


@router.get("")
async def list_agents(
    session: AsyncSession = Depends(get_public_schema_session),
    current_user: dict = Depends(get_current_user),
):
    tenant_id = await _get_tenant_id(session, current_user["tenant_schema"])
    rows = (
        await session.execute(
            select(AgentKey).where(AgentKey.tenant_id == tenant_id).order_by(AgentKey.created_at.desc())
        )
    ).scalars().all()
    return api_response(data=[
        {
            "id": str(row.id),
            "name": row.name,
            "is_active": row.is_active,
            "last_used_at": row.last_used_at.isoformat() if row.last_used_at else None,
            "last_heartbeat_at": row.last_heartbeat_at.isoformat() if row.last_heartbeat_at else None,
            "created_at": row.created_at.isoformat() if row.created_at else None,
        }
        for row in rows
    ])


@router.post("")
async def create_agent(
    req: Request,
    session: AsyncSession = Depends(get_public_schema_session),
    current_user: dict = Depends(get_current_user),
):
    body = await req.json()
    name = body.get("name", "Unnamed Agent")
    tenant_id = await _get_tenant_id(session, current_user["tenant_schema"])
    raw_key = generate_agent_api_key()
    agent = AgentKey(
        name=name,
        key_hash=hash_agent_api_key(raw_key),
        tenant_id=tenant_id,
    )
    session.add(agent)
    ip = req.client.host if req.client else "unknown"
    await log_audit(session, current_user["user_id"], "create_agent_key", "agent", ip, details={"name": name})
    await session.commit()
    await session.refresh(agent)
    return api_response(data={
        "id": str(agent.id),
        "name": agent.name,
        "api_key": raw_key,
    })


@router.post("/{agent_id}/revoke")
async def revoke_agent(
    agent_id: str,
    req: Request,
    session: AsyncSession = Depends(get_public_schema_session),
    current_user: dict = Depends(get_current_user),
):
    tenant_id = await _get_tenant_id(session, current_user["tenant_schema"])
    import uuid as _uuid
    result = await session.execute(
        select(AgentKey).where(AgentKey.id == _uuid.UUID(agent_id), AgentKey.tenant_id == tenant_id)
    )
    agent = result.scalar_one_or_none()
    if agent is None:
        raise NotFoundError("Agent not found")
    agent.is_active = False
    ip = req.client.host if req.client else "unknown"
    await log_audit(session, current_user["user_id"], "revoke_agent_key", "agent", ip, resource_id=agent_id)
    await session.commit()
    return api_response(data={"message": "Agent key revoked"})
