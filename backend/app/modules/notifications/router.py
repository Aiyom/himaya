import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_public_schema_session
from app.core.dependencies import get_current_user, require_role
from app.core.responses import api_response
from app.modules.notifications.service import (
    get_channels,
    test_channel,
    upsert_channel,
)
from app.modules.notifications.schemas import NotificationChannelUpdate

router = APIRouter(
    prefix="/api/v1/notifications",
    tags=["notifications"],
    dependencies=[Depends(require_role("admin", "platform_admin"))],
)


@router.get("/channels")
async def list_channels(
    session: AsyncSession = Depends(get_public_schema_session),
    current_user: dict = Depends(get_current_user),
):
    tenant_id = await _resolve_tenant_id(session, current_user)
    return api_response(data=await get_channels(session, tenant_id))


@router.put("/channels/{channel_type}")
async def save_channel(
    channel_type: str,
    data: NotificationChannelUpdate,
    session: AsyncSession = Depends(get_public_schema_session),
    current_user: dict = Depends(get_current_user),
):
    if channel_type not in ("email", "slack"):
        from app.core.exceptions import BadRequestError
        raise BadRequestError("Channel type must be 'email' or 'slack'")
    tenant_id = await _resolve_tenant_id(session, current_user)
    result = await upsert_channel(
        session, tenant_id, channel_type, data.model_dump(exclude_unset=True, mode="json")
    )
    return api_response(data=result)


@router.post("/channels/{channel_type}/test")
async def test_channel_endpoint(
    channel_type: str,
    session: AsyncSession = Depends(get_public_schema_session),
    current_user: dict = Depends(get_current_user),
):
    tenant_id = await _resolve_tenant_id(session, current_user)
    result = await test_channel(session, tenant_id, channel_type)
    return api_response(data=result)


async def _resolve_tenant_id(session: AsyncSession, current_user: dict) -> uuid.UUID:
    from sqlalchemy import select
    from app.modules.tenants.models import Tenant

    tenant_schema = current_user["tenant_schema"]
    result = await session.execute(
        select(Tenant.id).where(Tenant.schema_name == tenant_schema)
    )
    row = result.scalar_one_or_none()
    if row is None:
        from app.core.exceptions import NotFoundError
        raise NotFoundError("Tenant not found")
    return row
