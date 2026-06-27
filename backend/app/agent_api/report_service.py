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
    RemediationRequestRecord,
)
from app.agent_api.schemas import (
    ComplianceReportPayload,
    HeartbeatPayload,
    MonitorEventPayload,
    RemediationRequestPayload,
    RemediationResultPayload,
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


async def store_remediation_request(
    session: AsyncSession,
    payload: RemediationRequestPayload,
    tenant_schema: str,
    agent_id: str,
) -> RemediationRequestRecord:
    finding = payload.finding.model_dump()
    existing = (
        await session.execute(
            select(RemediationRequestRecord).where(
                RemediationRequestRecord.tenant_schema == tenant_schema,
                RemediationRequestRecord.remediation_type == payload.remediation_type,
                RemediationRequestRecord.finding_check_name == payload.finding.check_name,
                RemediationRequestRecord.status.in_(("pending_approval", "approved")),
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        return existing
    record = RemediationRequestRecord(
        id=UUID(payload.id),
        agent_id=agent_id,
        tenant_schema=tenant_schema,
        finding=finding,
        finding_check_name=payload.finding.check_name,
        remediation_type=payload.remediation_type,
        risk_level=payload.risk_level,
        steps=[step.model_dump() for step in payload.steps],
        rollback_steps=[step.model_dump() for step in payload.rollback_steps],
        dry_run_result=payload.dry_run_result,
        impact=payload.impact,
        downtime_estimate=payload.downtime_estimate,
        expected_after=payload.expected_after,
        status="pending_approval",
        expires_at=datetime.fromisoformat(payload.expires_at),
    )
    session.add(record)
    await session.flush()
    return record


async def store_remediation_result(
    session: AsyncSession,
    payload: RemediationResultPayload,
    tenant_schema: str,
    agent_id: str,
) -> RemediationRequestRecord:
    record = (
        await session.execute(
            select(RemediationRequestRecord).where(
                RemediationRequestRecord.id == UUID(payload.request_id),
                RemediationRequestRecord.tenant_schema == tenant_schema,
                RemediationRequestRecord.agent_id == agent_id,
                RemediationRequestRecord.status == "approved",
            )
        )
    ).scalar_one()
    record.status = payload.status
    record.execution_result = payload.model_dump()
    await session.flush()
    return record
