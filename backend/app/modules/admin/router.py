import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_public_schema_session
from app.core.dependencies import require_role
from app.core.exceptions import NotFoundError
from app.core.responses import api_response
from app.modules.admin.service import get_admin_overview, get_company_detail

router = APIRouter(
    prefix="/api/v1/admin",
    tags=["platform-admin"],
    dependencies=[Depends(require_role("platform_admin"))],
)


@router.get("/overview")
async def overview(session: AsyncSession = Depends(get_public_schema_session)):
    return api_response(data=await get_admin_overview(session))


@router.get("/companies/{tenant_id}")
async def company_detail(
    tenant_id: uuid.UUID,
    session: AsyncSession = Depends(get_public_schema_session),
):
    detail = await get_company_detail(session, tenant_id)
    if detail is None:
        raise NotFoundError("Company not found")
    return api_response(data=detail)
