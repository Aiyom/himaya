from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_public_schema_session
from app.core.dependencies import get_current_user
from app.core.exceptions import ForbiddenError, NotFoundError
from app.core.responses import api_response
from app.modules.security_events.schemas import EventDecision, EventNote
from app.modules.security_events.service import (
    add_event_note,
    get_event_for_user,
    list_security_events,
    update_event_status,
)

router = APIRouter(prefix="/api/v1/security-events", tags=["security-events"])


def _tenant_scope(current_user: dict, requested: str | None = None) -> str | None:
    if current_user["role"] == "platform_admin":
        return requested
    if requested and requested != current_user["tenant_schema"]:
        raise ForbiddenError("Cannot access another tenant's events")
    return current_user["tenant_schema"]


@router.get("")
async def events(
    tenant_schema: str | None = None,
    status: str | None = Query(default=None, pattern="^(new|investigating|resolved|false_positive)$"),
    severity: str | None = Query(default=None, pattern="^(critical|high|warning|info)$"),
    limit: int = Query(default=100, ge=1, le=250),
    session: AsyncSession = Depends(get_public_schema_session),
    current_user: dict = Depends(get_current_user),
):
    scoped_tenant = _tenant_scope(current_user, tenant_schema)
    return api_response(
        data=await list_security_events(session, scoped_tenant, status=status, severity=severity, limit=limit)
    )


@router.put("/{event_id}")
async def decide_event(
    event_id: uuid.UUID,
    body: EventDecision,
    session: AsyncSession = Depends(get_public_schema_session),
    current_user: dict = Depends(get_current_user),
):
    record = await get_event_for_user(session, event_id, None if current_user["role"] == "platform_admin" else current_user["tenant_schema"])
    if record is None:
        raise NotFoundError("Security event not found")
    data = await update_event_status(
        session,
        record,
        uuid.UUID(current_user["user_id"]),
        body.status,
        resolution=body.resolution,
        resolution_note=body.resolution_note,
        note=body.note,
    )
    return api_response(data=data)


@router.post("/{event_id}/notes")
async def add_note(
    event_id: uuid.UUID,
    body: EventNote,
    session: AsyncSession = Depends(get_public_schema_session),
    current_user: dict = Depends(get_current_user),
):
    record = await get_event_for_user(session, event_id, None if current_user["role"] == "platform_admin" else current_user["tenant_schema"])
    if record is None:
        raise NotFoundError("Security event not found")
    return api_response(
        data=await add_event_note(session, record, uuid.UUID(current_user["user_id"]), body.note)
    )
