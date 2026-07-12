from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent_api.report_models import AgentEventRecord
from app.modules.tenants.models import Tenant


def serialize_event(record: AgentEventRecord, company_name: str | None = None) -> dict:
    return {
        "id": str(record.id),
        "agent_id": record.agent_id,
        "tenant_schema": record.tenant_schema,
        "company_name": company_name,
        "event_type": record.event_type,
        "severity": record.severity,
        "risk_score": record.risk_score,
        "details": record.details,
        "related_controls": record.related_controls,
        "recommended_action": record.recommended_action,
        "status": record.status,
        "assignee_id": str(record.assignee_id) if record.assignee_id else None,
        "resolution": record.resolution,
        "resolution_note": record.resolution_note,
        "investigation_notes": record.investigation_notes,
        "resolved_at": record.resolved_at,
        "created_at": record.created_at,
        "updated_at": record.updated_at,
    }


async def list_security_events(
    session: AsyncSession,
    tenant_schema: str | None,
    status: str | None = None,
    severity: str | None = None,
    limit: int = 100,
) -> dict:
    stmt = (
        select(AgentEventRecord, Tenant.name)
        .outerjoin(Tenant, Tenant.schema_name == AgentEventRecord.tenant_schema)
        .order_by(AgentEventRecord.created_at.desc())
        .limit(min(max(limit, 1), 250))
    )
    if tenant_schema:
        stmt = stmt.where(AgentEventRecord.tenant_schema == tenant_schema)
    if status:
        stmt = stmt.where(AgentEventRecord.status == status)
    if severity:
        stmt = stmt.where(AgentEventRecord.severity == severity)

    rows = (await session.execute(stmt)).all()
    events = [serialize_event(record, company_name) for record, company_name in rows]
    summary = await get_security_event_summary(session, tenant_schema)
    return {"events": events, "summary": summary}


async def get_security_event_summary(session: AsyncSession, tenant_schema: str | None) -> dict:
    stmt = select(
        AgentEventRecord.status,
        AgentEventRecord.severity,
        func.count(AgentEventRecord.id),
    ).group_by(AgentEventRecord.status, AgentEventRecord.severity)
    if tenant_schema:
        stmt = stmt.where(AgentEventRecord.tenant_schema == tenant_schema)

    result = await session.execute(stmt)
    summary = {
        "total": 0,
        "open": 0,
        "critical": 0,
        "high": 0,
        "investigating": 0,
        "resolved": 0,
        "false_positive": 0,
    }
    for status, severity, count in result.all():
        count = int(count)
        summary["total"] += count
        if status not in ("resolved", "false_positive"):
            summary["open"] += count
        if status in summary:
            summary[status] += count
        if severity in ("critical", "high"):
            summary[severity] += count
    return summary


async def get_event_for_user(
    session: AsyncSession,
    event_id: uuid.UUID,
    tenant_schema: str | None,
) -> AgentEventRecord | None:
    stmt = select(AgentEventRecord).where(AgentEventRecord.id == event_id)
    if tenant_schema:
        stmt = stmt.where(AgentEventRecord.tenant_schema == tenant_schema)
    return (await session.execute(stmt)).scalar_one_or_none()


async def update_event_status(
    session: AsyncSession,
    record: AgentEventRecord,
    user_id: uuid.UUID,
    status: str,
    resolution: str | None = None,
    resolution_note: str | None = None,
    note: str | None = None,
) -> dict:
    now = datetime.now(UTC)
    notes = list(record.investigation_notes or [])
    if note:
        notes.append({"user_id": str(user_id), "note": note, "created_at": now.isoformat()})
    record.status = status
    record.assignee_id = user_id if status == "investigating" else record.assignee_id
    record.resolution = resolution if status in ("resolved", "false_positive") else None
    record.resolution_note = resolution_note if status in ("resolved", "false_positive") else None
    record.resolved_at = now if status in ("resolved", "false_positive") else None
    record.investigation_notes = notes
    await session.flush()
    return serialize_event(record)


async def add_event_note(
    session: AsyncSession,
    record: AgentEventRecord,
    user_id: uuid.UUID,
    note: str,
) -> dict:
    now = datetime.now(UTC)
    notes = list(record.investigation_notes or [])
    notes.append({"user_id": str(user_id), "note": note, "created_at": now.isoformat()})
    record.investigation_notes = notes
    if record.status == "new":
        record.status = "investigating"
        record.assignee_id = user_id
    await session.flush()
    return serialize_event(record)
