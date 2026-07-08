import uuid
from datetime import timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_public_schema_session
from app.core.dependencies import get_current_user
from app.core.exceptions import NotFoundError
from app.core.responses import api_response
from app.modules.privacy_ops.models import ConsentRecord, DSRRequest, IncidentRecord, RetentionTask, VendorAssessment
from app.modules.privacy_ops.schemas import ConsentCreate, DSRCreate, IncidentCreate, RetentionCreate, StatusUpdate, VendorCreate

router = APIRouter(prefix="/api/v1/privacy-ops", tags=["privacy-operations"], dependencies=[Depends(get_current_user)])


async def _list(session, model, tenant):
    rows = (await session.execute(select(model).where(model.tenant_schema == tenant).order_by(model.created_at.desc()).limit(200))).scalars().all()
    return [{c.name: getattr(row, c.name) for c in row.__table__.columns} for row in rows]


async def _create(session, model, tenant, data):
    row = model(tenant_schema=tenant, **data)
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return {c.name: getattr(row, c.name) for c in row.__table__.columns}


@router.get("/{resource}")
async def list_records(resource: str, session: AsyncSession = Depends(get_public_schema_session), user: dict = Depends(get_current_user)):
    models = {"dsr": DSRRequest, "consents": ConsentRecord, "incidents": IncidentRecord, "retention": RetentionTask, "vendors": VendorAssessment}
    if resource not in models:
        raise NotFoundError("Privacy resource not found")
    return api_response(data=await _list(session, models[resource], user["tenant_schema"]))


@router.post("/dsr")
async def create_dsr(body: DSRCreate, session: AsyncSession = Depends(get_public_schema_session), user: dict = Depends(get_current_user)):
    return api_response(data=await _create(session, DSRRequest, user["tenant_schema"], body.model_dump()))


@router.post("/consents")
async def create_consent(body: ConsentCreate, session: AsyncSession = Depends(get_public_schema_session), user: dict = Depends(get_current_user)):
    return api_response(data=await _create(session, ConsentRecord, user["tenant_schema"], body.model_dump()))


@router.post("/incidents")
async def create_incident(body: IncidentCreate, session: AsyncSession = Depends(get_public_schema_session), user: dict = Depends(get_current_user)):
    data = body.model_dump()
    data["notification_due_at"] = body.discovered_at + timedelta(hours=72)
    return api_response(data=await _create(session, IncidentRecord, user["tenant_schema"], data))


@router.post("/retention")
async def create_retention(body: RetentionCreate, session: AsyncSession = Depends(get_public_schema_session), user: dict = Depends(get_current_user)):
    return api_response(data=await _create(session, RetentionTask, user["tenant_schema"], body.model_dump()))


@router.post("/vendors")
async def create_vendor(body: VendorCreate, session: AsyncSession = Depends(get_public_schema_session), user: dict = Depends(get_current_user)):
    return api_response(data=await _create(session, VendorAssessment, user["tenant_schema"], body.model_dump()))


@router.patch("/{resource}/{record_id}")
async def update_status(resource: str, record_id: uuid.UUID, body: StatusUpdate, session: AsyncSession = Depends(get_public_schema_session), user: dict = Depends(get_current_user)):
    models = {"dsr": DSRRequest, "consents": ConsentRecord, "incidents": IncidentRecord, "retention": RetentionTask, "vendors": VendorAssessment}
    model = models.get(resource)
    if model is None:
        raise NotFoundError("Privacy resource not found")
    row = (await session.execute(select(model).where(model.id == record_id, model.tenant_schema == user["tenant_schema"]))).scalar_one_or_none()
    if row is None:
        raise NotFoundError("Record not found")
    for key, value in body.model_dump(exclude_unset=True).items():
        if hasattr(row, key):
            setattr(row, key, value)
    await session.commit()
    await session.refresh(row)
    return api_response(data={c.name: getattr(row, c.name) for c in row.__table__.columns})
