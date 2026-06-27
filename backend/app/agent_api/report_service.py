from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent_api.models import AgentKey
from app.agent_api.report_models import (
    AgentEventRecord,
    AgentHeartbeatRecord,
    AuditFindingRecord,
    ComplianceReportRecord,
)
from app.agent_api.schemas import (
    ComplianceReportPayload,
    HeartbeatPayload,
    MonitorEventPayload,
)


async def _get_agent_key(session: AsyncSession, agent_id: str) -> AgentKey:
    return (
        await session.execute(select(AgentKey).where(AgentKey.id == UUID(agent_id)))
    ).scalar_one()


async def store_compliance_report(
    session: AsyncSession,
    report: ComplianceReportPayload,
    tenant_schema: str,
    agent_id: str,
    signature: str,
) -> ComplianceReportRecord:
    scores = [item.model_dump() for item in report.frameworks]
    passed = sum(item.passed for item in report.frameworks)
    failed = sum(item.failed for item in report.frameworks)
    manual = sum(item.manual for item in report.frameworks)
    checked = passed + failed
    record = ComplianceReportRecord(
        agent_id=agent_id,
        tenant_schema=tenant_schema,
        framework_scores=scores,
        score_percent=round(passed / checked * 100, 1) if checked else 0.0,
        passed_controls=passed,
        failed_controls=failed,
        manual_controls=manual,
        hmac_signature=signature,
    )
    session.add(record)
    await session.flush()
    for finding in report.audit_findings:
        session.add(
            AuditFindingRecord(
                compliance_report_id=record.id,
                **finding.model_dump(),
            )
        )
    agent_key = await _get_agent_key(session, agent_id)
    agent_key.last_scan_at = datetime.now(UTC)
    await session.flush()
    return record


async def store_monitor_event(
    session: AsyncSession,
    event: MonitorEventPayload,
    tenant_schema: str,
    agent_id: str,
) -> AgentEventRecord:
    record = AgentEventRecord(
        agent_id=agent_id,
        tenant_schema=tenant_schema,
        event_type=event.event_type,
        severity=event.severity,
        risk_score=event.risk_score,
        details=event.details,
        related_controls=event.related_controls,
        recommended_action=event.recommended_action,
    )
    session.add(record)
    await session.flush()
    return record


async def store_heartbeat(
    session: AsyncSession,
    heartbeat: HeartbeatPayload,
    tenant_schema: str,
    agent_id: str,
) -> AgentHeartbeatRecord:
    record = AgentHeartbeatRecord(
        agent_id=agent_id,
        tenant_schema=tenant_schema,
        metrics=heartbeat.metrics,
    )
    session.add(record)
    agent_key = await _get_agent_key(session, agent_id)
    agent_key.last_heartbeat_at = datetime.now(UTC)
    await session.flush()
    return record
