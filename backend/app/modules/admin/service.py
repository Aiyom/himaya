import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import distinct, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent_api.models import AgentKey
from app.agent_api.read_service import get_security_snapshot, serialize_remediation
from app.agent_api.report_models import (
    AuditFindingRecord,
    ComplianceReportRecord,
    RemediationRequestRecord,
)
from app.core.exceptions import ForbiddenError
from app.modules.auth.models import User
from app.modules.discovery.models import ScanFindingRecord, ScanReportRecord
from app.modules.discovery.service import get_latest_discovery
from app.modules.tenants.models import Tenant


def compliance_score(high_risk_findings: int) -> float:
    if high_risk_findings == 0:
        return 100.0
    return round(max(35.0, 100.0 - min(high_risk_findings * 8.0, 65.0)), 1)


def company_status(scans_count: int, findings_count: int, high_risk_findings: int) -> str:
    if scans_count == 0:
        return "not_scanned"
    if high_risk_findings > 0:
        return "critical"
    if findings_count > 0:
        return "attention"
    return "clear"


async def list_company_summaries(session: AsyncSession) -> list[dict]:
    tenants = (
        await session.execute(
            select(Tenant)
            .where(Tenant.is_internal.is_(False))
            .order_by(Tenant.created_at.desc())
        )
    ).scalars().all()
    companies = []
    for tenant in tenants:
        online_after = datetime.now(UTC) - timedelta(minutes=3)
        users_count = (
            await session.execute(
                select(func.count()).select_from(User).where(User.tenant_id == tenant.id)
            )
        ).scalar_one()
        agent_stats = (
            await session.execute(
                select(
                    func.count(AgentKey.id),
                    func.count(AgentKey.id).filter(
                        AgentKey.is_active.is_(True),
                        AgentKey.last_heartbeat_at >= online_after,
                    ),
                    func.max(AgentKey.last_heartbeat_at),
                ).where(AgentKey.tenant_id == tenant.id)
            )
        ).one()
        reports = (
            await session.execute(
                select(ScanReportRecord)
                .where(ScanReportRecord.tenant_schema == tenant.schema_name)
                .order_by(ScanReportRecord.created_at.desc())
            )
        ).scalars().all()
        latest_report = reports[0] if reports else None
        pii_findings_count = 0
        pii_high_risk_findings = 0
        affected_tables = 0
        matched_values = 0
        if latest_report is not None:
            finding_stats = (
                await session.execute(
                    select(
                        func.count(ScanFindingRecord.id),
                        func.count(ScanFindingRecord.id).filter(ScanFindingRecord.nca_level >= 3),
                        func.count(distinct(ScanFindingRecord.table_name)),
                        func.coalesce(func.sum(ScanFindingRecord.count), 0),
                    ).where(ScanFindingRecord.scan_report_id == latest_report.id)
                )
            ).one()
            (
                pii_findings_count,
                pii_high_risk_findings,
                affected_tables,
                matched_values,
            ) = finding_stats
        compliance = (
            await session.execute(
                select(ComplianceReportRecord)
                .where(ComplianceReportRecord.tenant_schema == tenant.schema_name)
                .order_by(ComplianceReportRecord.created_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        findings_count = pii_findings_count
        high_risk_findings = pii_high_risk_findings
        if compliance is not None:
            security_stats = (
                await session.execute(
                    select(
                        func.count(AuditFindingRecord.id),
                        func.count(AuditFindingRecord.id).filter(
                            AuditFindingRecord.status == "fail",
                            AuditFindingRecord.severity.in_(("critical", "high")),
                        ),
                    ).where(
                        AuditFindingRecord.compliance_report_id == compliance.id
                    )
                )
            ).one()
            findings_count, high_risk_findings = security_stats
        pending_remediations = (
            await session.execute(
                select(func.count(RemediationRequestRecord.id)).where(
                    RemediationRequestRecord.tenant_schema == tenant.schema_name,
                    RemediationRequestRecord.status == "pending_approval",
                )
            )
        ).scalar_one()
        last_scan_at = (
            compliance.created_at
            if compliance
            and (latest_report is None or compliance.created_at >= latest_report.created_at)
            else latest_report.created_at
            if latest_report
            else None
        )
        scan_state = len(reports) + (1 if compliance else 0)
        companies.append(
            {
                "id": str(tenant.id),
                "name": tenant.name,
                "schema_name": tenant.schema_name,
                "is_active": tenant.is_active,
                "users_count": users_count,
                "agents_count": agent_stats[0],
                "active_agents": agent_stats[1],
                "last_agent_seen_at": agent_stats[2],
                "scans_count": len(reports),
                "last_scan_at": last_scan_at,
                "findings_count": findings_count,
                "high_risk_findings": high_risk_findings,
                "pii_findings_count": pii_findings_count,
                "pending_remediations": pending_remediations,
                "affected_tables": affected_tables,
                "matched_values": matched_values,
                "compliance_score": compliance.score_percent if compliance else None,
                "status": company_status(
                    scan_state, findings_count, high_risk_findings
                ),
            }
        )
    return companies


async def get_admin_overview(session: AsyncSession) -> dict:
    companies = await list_company_summaries(session)
    return {
        "companies": companies,
        "totals": {
            "companies": len(companies),
            "scanned_companies": sum(item["scans_count"] > 0 for item in companies),
            "active_agents": sum(item["active_agents"] for item in companies),
            "findings": sum(item["findings_count"] for item in companies),
            "high_risk_findings": sum(item["high_risk_findings"] for item in companies),
        },
    }


async def get_company_detail(session: AsyncSession, tenant_id: uuid.UUID) -> dict | None:
    tenant = (
        await session.execute(
            select(Tenant).where(
                Tenant.id == tenant_id,
                Tenant.is_internal.is_(False),
            )
        )
    ).scalar_one_or_none()
    if tenant is None:
        return None
    companies = await list_company_summaries(session)
    company = next(item for item in companies if item["id"] == str(tenant.id))
    discovery = await get_latest_discovery(session, tenant_schema=tenant.schema_name)
    remediations = await list_remediations(session, tenant.schema_name)
    security = await get_security_snapshot(session, tenant.schema_name)
    return {
        "company": company,
        "discovery": discovery,
        "remediations": remediations,
        "security": security,
    }


def _serialize_remediation(record: RemediationRequestRecord) -> dict:
    return {"tenant_schema": record.tenant_schema, **serialize_remediation(record)}


async def list_remediations(session: AsyncSession, tenant_schema: str | None = None) -> list[dict]:
    query = select(RemediationRequestRecord).order_by(RemediationRequestRecord.created_at.desc())
    if tenant_schema:
        query = query.where(RemediationRequestRecord.tenant_schema == tenant_schema)
    records = (await session.execute(query)).scalars().all()
    return [_serialize_remediation(record) for record in records]


async def decide_remediation(
    session: AsyncSession,
    request_id: uuid.UUID,
    user_id: uuid.UUID,
    decision: str,
) -> dict | None:
    record = await session.get(RemediationRequestRecord, request_id)
    if record is None or record.status != "pending_approval":
        return None
    now = datetime.now(UTC)
    if record.expires_at <= now:
        record.status = "expired"
    elif decision == "approved":
        approver = await session.get(User, user_id)
        if record.risk_level >= 3 and (approver is None or not approver.mfa_enabled):
            raise ForbiddenError("MFA is required to approve high-risk remediation")
        if not record.steps:
            raise ForbiddenError("Recommendation-only findings require manual resolution")
        record.status = "approved"
        record.approved_by = user_id
        record.approved_at = now
    else:
        record.status = "rejected"
        record.approved_by = user_id
        record.approved_at = now
    await session.commit()
    return _serialize_remediation(record)
