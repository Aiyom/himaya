import uuid

from sqlalchemy import distinct, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent_api.models import AgentKey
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
        users_count = (
            await session.execute(
                select(func.count()).select_from(User).where(User.tenant_id == tenant.id)
            )
        ).scalar_one()
        agent_stats = (
            await session.execute(
                select(
                    func.count(AgentKey.id),
                    func.count(AgentKey.id).filter(AgentKey.is_active.is_(True)),
                    func.max(AgentKey.last_used_at),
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
        findings_count = 0
        high_risk_findings = 0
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
            findings_count, high_risk_findings, affected_tables, matched_values = finding_stats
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
                "last_scan_at": latest_report.created_at if latest_report else None,
                "findings_count": findings_count,
                "high_risk_findings": high_risk_findings,
                "affected_tables": affected_tables,
                "matched_values": matched_values,
                "compliance_score": (
                    compliance_score(high_risk_findings) if reports else None
                ),
                "status": company_status(
                    len(reports), findings_count, high_risk_findings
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
    return {"company": company, "discovery": discovery}
