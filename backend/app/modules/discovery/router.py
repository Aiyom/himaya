from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_public_schema_session
from app.core.dependencies import get_current_user
from app.core.responses import api_response
from app.modules.discovery.service import get_dashboard_stats, get_latest_discovery

router = APIRouter(prefix="/api/v1/discovery", tags=["discovery"])


@router.get("/latest")
async def latest(
    session: AsyncSession = Depends(get_public_schema_session),
    current_user: dict = Depends(get_current_user),
):
    data = await get_latest_discovery(session, tenant_schema=current_user["tenant_schema"])
    return api_response(data=data)


@router.get("/stats")
async def stats(
    session: AsyncSession = Depends(get_public_schema_session),
    current_user: dict = Depends(get_current_user),
):
    data = await get_dashboard_stats(session, tenant_schema=current_user["tenant_schema"])
    return api_response(data=data)
