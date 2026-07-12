from datetime import UTC, datetime, timedelta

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
from app.modules.tenants.models import Tenant

_SEVERITY_ORDER = {"critical": 0, "high": 1, "warning": 2, "info": 3}


def serialize_remediation(record: RemediationRequestRecord) -> dict:
    return {
        "id": str(record.id),
        "finding": record.finding,
        "remediation_type": record.remediation_type,
        "risk_level": record.risk_level,
        "steps": record.steps,
        "dry_run_result": record.dry_run_result,
        "impact": record.impact,
        "downtime_estimate": record.downtime_estimate,
        "expected_after": record.expected_after,
        "status": record.status,
        "approved_at": record.approved_at,
        "expires_at": record.expires_at,
        "execution_result": record.execution_result,
        "created_at": record.created_at,
    }


async def get_security_snapshot(session: AsyncSession, tenant_schema: str) -> dict:
    tenant = (
        await session.execute(select(Tenant).where(Tenant.schema_name == tenant_schema))
    ).scalar_one_or_none()
    reports = (
        await session.execute(
            select(ComplianceReportRecord)
            .where(ComplianceReportRecord.tenant_schema == tenant_schema)
            .order_by(ComplianceReportRecord.created_at.desc())
            .limit(12)
        )
    ).scalars().all()
    latest = reports[0] if reports else None
    findings = []
    if latest is not None:
        findings = (
            await session.execute(
                select(AuditFindingRecord).where(
                    AuditFindingRecord.compliance_report_id == latest.id
                )
            )
        ).scalars().all()
        findings = sorted(
            findings,
            key=lambda item: (
                0 if item.status == "fail" else 1,
                _SEVERITY_ORDER.get(item.severity, 4),
                item.auditor,
            ),
        )

    events = (
        await session.execute(
            select(AgentEventRecord)
            .where(AgentEventRecord.tenant_schema == tenant_schema)
            .order_by(AgentEventRecord.created_at.desc())
            .limit(50)
        )
    ).scalars().all()
    heartbeats = (
        await session.execute(
            select(AgentHeartbeatRecord)
            .where(AgentHeartbeatRecord.tenant_schema == tenant_schema)
            .order_by(AgentHeartbeatRecord.created_at.desc())
            .limit(24)
        )
    ).scalars().all()
    remediations = (
        await session.execute(
            select(RemediationRequestRecord)
            .where(RemediationRequestRecord.tenant_schema == tenant_schema)
            .order_by(RemediationRequestRecord.created_at.desc())
            .limit(100)
        )
    ).scalars().all()
    agents = []
    if tenant is not None:
        keys = (
            await session.execute(
                select(AgentKey)
                .where(AgentKey.tenant_id == tenant.id)
                .order_by(AgentKey.created_at.desc())
            )
        ).scalars().all()
        online_after = datetime.now(UTC) - timedelta(minutes=3)
        agents = [
            {
                "id": str(key.id),
                "name": key.name,
                "is_active": key.is_active,
                "is_online": bool(
                    key.is_active
                    and key.last_heartbeat_at
                    and key.last_heartbeat_at >= online_after
                ),
                "last_heartbeat_at": key.last_heartbeat_at,
                "last_scan_at": key.last_scan_at,
            }
            for key in keys
        ]

    failed = sum(item.status == "fail" for item in findings)
    critical = sum(
        item.status == "fail" and item.severity in ("critical", "high")
        for item in findings
    )
    return {
        "company": {
            "name": tenant.name if tenant else tenant_schema,
            "schema_name": tenant_schema,
        },
        "summary": {
            "score": latest.score_percent if latest else 0,
            "total_findings": len(findings),
            "failed_findings": failed,
            "critical_findings": critical,
            "manual_findings": sum(item.status == "manual" for item in findings),
            "pending_remediations": sum(
                item.status == "pending_approval" for item in remediations
            ),
            "online_agents": sum(item["is_online"] for item in agents),
        },
        "latest_report": (
            {
                "id": str(latest.id),
                "score_percent": latest.score_percent,
                "passed_controls": latest.passed_controls,
                "failed_controls": latest.failed_controls,
                "manual_controls": latest.manual_controls,
                "framework_scores": latest.framework_scores,
                "created_at": latest.created_at,
            }
            if latest
            else None
        ),
        "history": [
            {
                "id": str(report.id),
                "score_percent": report.score_percent,
                "framework_scores": report.framework_scores,
                "created_at": report.created_at,
            }
            for report in reversed(reports)
        ],
        "findings": [
            {
                "id": str(item.id),
                "auditor": item.auditor,
                "check_name": item.check_name,
                "status": item.status,
                "severity": item.severity,
                "detail": item.detail,
                "evidence": item.evidence,
                "controls": item.controls,
            }
            for item in findings
        ],
        "events": [
            {
                "id": str(item.id),
                "event_type": item.event_type,
                "severity": item.severity,
                "risk_score": item.risk_score,
                "details": item.details,
                "related_controls": item.related_controls,
                "recommended_action": item.recommended_action,
                "status": item.status,
                "assignee_id": str(item.assignee_id) if item.assignee_id else None,
                "resolution": item.resolution,
                "resolution_note": item.resolution_note,
                "investigation_notes": item.investigation_notes,
                "resolved_at": item.resolved_at,
                "created_at": item.created_at,
                "updated_at": item.updated_at,
            }
            for item in events
        ],
        "heartbeats": [
            {"id": str(item.id), "metrics": item.metrics, "created_at": item.created_at}
            for item in reversed(heartbeats)
        ],
        "agents": agents,
        "remediations": [serialize_remediation(item) for item in remediations],
    }
