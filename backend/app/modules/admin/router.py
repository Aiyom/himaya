import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_public_schema_session
from app.core.dependencies import get_current_user, require_role
from app.core.exceptions import NotFoundError
from app.core.responses import api_response
from app.modules.admin.service import (
    decide_remediation,
    get_admin_overview,
    get_company_detail,
    list_remediations,
)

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


@router.get("/remediations")
async def remediations(
    tenant_schema: str | None = None,
    session: AsyncSession = Depends(get_public_schema_session),
):
    return api_response(data=await list_remediations(session, tenant_schema))


@router.post("/remediations/{request_id}/approve")
async def approve_remediation(
    request_id: uuid.UUID,
    session: AsyncSession = Depends(get_public_schema_session),
    current_user: dict = Depends(get_current_user),
):
    record = await decide_remediation(
        session, request_id, uuid.UUID(current_user["user_id"]), "approved"
    )
    if record is None:
        raise NotFoundError("Pending remediation not found")
    return api_response(data=record)


@router.post("/remediations/{request_id}/reject")
async def reject_remediation(
    request_id: uuid.UUID,
    session: AsyncSession = Depends(get_public_schema_session),
    current_user: dict = Depends(get_current_user),
):
    record = await decide_remediation(
        session, request_id, uuid.UUID(current_user["user_id"]), "rejected"
    )
    if record is None:
        raise NotFoundError("Pending remediation not found")
    return api_response(data=record)
