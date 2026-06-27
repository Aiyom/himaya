import uuid

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_public_schema_session
from app.core.dependencies import get_current_user
from app.core.exceptions import NotFoundError
from app.core.responses import api_response
from app.modules.audit.service import log_audit
from app.modules.ropa.models import ProcessingActivity
from app.modules.ropa.schemas import (
    ProcessingActivityCreate,
    ProcessingActivityResponse,
    ProcessingActivityUpdate,
)

router = APIRouter(prefix="/api/v1/ropa", tags=["ropa"])


async def _get_activity(session: AsyncSession, activity_id: str, tenant_schema: str) -> ProcessingActivity:
    result = await session.execute(
        select(ProcessingActivity).where(
            ProcessingActivity.id == uuid.UUID(activity_id),
            ProcessingActivity.tenant_schema == tenant_schema,
        )
    )
    row = result.scalar_one_or_none()
    if row is None:
        raise NotFoundError("Activity not found")
    return row


@router.get("/activities")
async def list_activities(
    session: AsyncSession = Depends(get_public_schema_session),
    current_user: dict = Depends(get_current_user),
):
    rows = (
        await session.execute(
            select(ProcessingActivity)
            .where(ProcessingActivity.tenant_schema == current_user["tenant_schema"])
            .order_by(ProcessingActivity.created_at.desc())
        )
    ).scalars().all()
    data = [ProcessingActivityResponse.model_validate(row, from_attributes=True).model_dump(mode="json") for row in rows]
    return api_response(data=data)


@router.post("/activities")
async def create_activity(
    request: ProcessingActivityCreate,
    req: Request,
    session: AsyncSession = Depends(get_public_schema_session),
    current_user: dict = Depends(get_current_user),
):
    row = ProcessingActivity(tenant_schema=current_user["tenant_schema"], **request.model_dump())
    session.add(row)
    ip = req.client.host if req.client else "unknown"
    await log_audit(
        session, current_user["user_id"], "create_activity", "ropa", ip,
        resource_id=str(row.id), details={"name": request.name},
    )
    await session.commit()
    await session.refresh(row)
    return api_response(data=ProcessingActivityResponse.model_validate(row, from_attributes=True).model_dump(mode="json"))


@router.put("/activities/{activity_id}")
async def update_activity(
    activity_id: str,
    request: ProcessingActivityUpdate,
    req: Request,
    session: AsyncSession = Depends(get_public_schema_session),
    current_user: dict = Depends(get_current_user),
):
    row = await _get_activity(session, activity_id, current_user["tenant_schema"])
    updates = request.model_dump(exclude_unset=True)
    for key, value in updates.items():
        setattr(row, key, value)
    ip = req.client.host if req.client else "unknown"
    await log_audit(
        session, current_user["user_id"], "update_activity", "ropa", ip,
        resource_id=activity_id, details={"fields": list(updates.keys())},
    )
    await session.commit()
    await session.refresh(row)
    return api_response(data=ProcessingActivityResponse.model_validate(row, from_attributes=True).model_dump(mode="json"))


@router.delete("/activities/{activity_id}")
async def delete_activity(
    activity_id: str,
    req: Request,
    session: AsyncSession = Depends(get_public_schema_session),
    current_user: dict = Depends(get_current_user),
):
    row = await _get_activity(session, activity_id, current_user["tenant_schema"])
    ip = req.client.host if req.client else "unknown"
    await log_audit(
        session, current_user["user_id"], "delete_activity", "ropa", ip,
        resource_id=activity_id, details={"name": row.name},
    )
    await session.delete(row)
    await session.commit()
    return api_response(data={"deleted": True})


@router.get("/activities/export")
async def export_activities_csv(
    session: AsyncSession = Depends(get_public_schema_session),
    current_user: dict = Depends(get_current_user),
):
    from fastapi.responses import Response
    import csv
    import io

    rows = (
        await session.execute(
            select(ProcessingActivity)
            .where(ProcessingActivity.tenant_schema == current_user["tenant_schema"])
            .order_by(ProcessingActivity.created_at.desc())
        )
    ).scalars().all()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["النشاط", "الغرض", "الأساس النظامي", "فئات البيانات", "المستلمون", "مدة الاحتفاظ"])
    for row in rows:
        writer.writerow([
            row.name, row.purpose, row.legal_basis,
            " / ".join(row.data_categories), " / ".join(row.recipients),
            row.retention_period,
        ])

    content = "﻿" + buf.getvalue()
    return Response(
        content=content.encode("utf-8-sig"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="ropa_registry.csv"'},
    )
