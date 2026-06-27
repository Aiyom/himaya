from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent_api.read_service import get_security_snapshot
from app.core.database import get_public_schema_session
from app.core.dependencies import get_current_user
from app.core.responses import api_response
from app.modules.discovery.service import get_dashboard_stats

router = APIRouter(prefix="/api/v1/dashboard", tags=["dashboard"])


@router.get("/stats")
async def dashboard_stats(
    session: AsyncSession = Depends(get_public_schema_session),
    current_user: dict = Depends(get_current_user),
):
    return api_response(data=await get_dashboard_stats(session, tenant_schema=current_user["tenant_schema"]))


@router.get("/security")
async def dashboard_security(
    session: AsyncSession = Depends(get_public_schema_session),
    current_user: dict = Depends(get_current_user),
):
    return api_response(
        data=await get_security_snapshot(session, current_user["tenant_schema"])
    )
