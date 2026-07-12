import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_public_schema_session
from app.core.dependencies import get_current_user, require_role
from app.core.exceptions import NotFoundError
from app.core.responses import api_response
from app.modules.admin.plan_service import get_plans, update_plan
from app.modules.admin.schemas import CompanyProfileUpdate, PlanUpdate
from app.modules.admin.service import (
    decide_remediation,
    get_admin_overview,
    get_agents_health,
    get_company_detail,
    list_remediations,
    update_company_profile,
)

router = APIRouter(
    prefix="/api/v1/admin",
    tags=["platform-admin"],
    dependencies=[Depends(require_role("platform_admin"))],
)


@router.get("/overview")
async def overview(session: AsyncSession = Depends(get_public_schema_session)):
    return api_response(data=await get_admin_overview(session))


@router.get("/agents-health")
async def agents_health(session: AsyncSession = Depends(get_public_schema_session)):
    return api_response(data=await get_agents_health(session))


@router.get("/companies/{tenant_id}")
async def company_detail(
    tenant_id: uuid.UUID,
    session: AsyncSession = Depends(get_public_schema_session),
):
    detail = await get_company_detail(session, tenant_id)
    if detail is None:
        raise NotFoundError("Company not found")
    return api_response(data=detail)


@router.put("/companies/{tenant_id}")
async def update_company(
    tenant_id: uuid.UUID,
    data: CompanyProfileUpdate,
    session: AsyncSession = Depends(get_public_schema_session),
):
    result = await update_company_profile(session, tenant_id, data.model_dump(exclude_unset=True))
    if result is None:
        raise NotFoundError("Company not found")
    return api_response(data=result)


@router.get("/plans")
async def list_plans(session: AsyncSession = Depends(get_public_schema_session)):
    return api_response(data=await get_plans(session))


@router.put("/plans/{plan_id}")
async def edit_plan(
    plan_id: uuid.UUID,
    data: PlanUpdate,
    session: AsyncSession = Depends(get_public_schema_session),
):
    result = await update_plan(session, plan_id, data.model_dump(exclude_unset=True))
    if result is None:
        raise NotFoundError("Plan not found")
    return api_response(data=result)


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
