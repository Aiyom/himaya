from collections import defaultdict
import hashlib

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent_api.schemas import ScanReport
from app.modules.discovery.models import ScanFindingRecord, ScanReportRecord


async def store_scan_report(
    session: AsyncSession,
    report: ScanReport,
    tenant_schema: str,
    agent_id: str | None = None,
    hmac_signature: str | None = None,
) -> ScanReportRecord:
    trusted_agent_id = agent_id or report.agent_id
    scan_id = report.scan_id or hashlib.sha256(
        f"{trusted_agent_id}:{report.timestamp}".encode("utf-8")
    ).hexdigest()
    record = ScanReportRecord(
        agent_id=trusted_agent_id,
        scan_id=scan_id,
        tenant_schema=tenant_schema,
        source_type=report.source_type or report.database_type or "unknown",
        source_name=report.source_name or report.database_version or report.database_type or "unknown",
        hmac_signature=hmac_signature or report.hmac_signature or report.signature,
    )
    session.add(record)
    await session.flush()
    findings: list[dict] = [item.model_dump() for item in report.findings]
    for table in report.tables:
        for column in table.columns:
            for detection in column.pii_types:
                findings.append(
                    {
                        "table_name": f"{table.schema_name}.{table.table_name}",
                        "column_name": column.column_name,
                        "pii_type": detection.pii_type,
                        "count": detection.match_count,
                        "nca_level": detection.nca_level,
                        "confidence": detection.confidence,
                        "sample_detected": detection.sample_match_rate > 0,
                    }
                )
    for item in findings:
        session.add(
            ScanFindingRecord(
                scan_report_id=record.id,
                table_name=item["table_name"],
                column_name=item["column_name"],
                pii_type=item["pii_type"],
                count=item["count"],
                nca_level=item["nca_level"],
                confidence=item.get("confidence", 1.0),
                sample_detected=item["sample_detected"],
            )
        )
    await session.flush()
    return record


async def get_latest_discovery(session: AsyncSession, tenant_schema: str | None = None) -> dict:
    if not tenant_schema:
        raise ValueError("tenant_schema is required")
    query = (
        select(ScanReportRecord)
        .where(ScanReportRecord.tenant_schema == tenant_schema)
        .order_by(ScanReportRecord.created_at.desc())
    )
    report = (await session.execute(query.limit(1))).scalar_one_or_none()
    if report is None:
        return {
            "scan_id": None,
            "source_type": None,
            "source_name": None,
            "findings_count": 0,
            "tables": [],
        }

    rows = (
        await session.execute(
            select(ScanFindingRecord).where(ScanFindingRecord.scan_report_id == report.id)
        )
    ).scalars().all()
    grouped: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        grouped[row.table_name].append(
            {
                "table_name": row.table_name,
                "column_name": row.column_name,
                "pii_type": row.pii_type,
                "count": row.count,
                "nca_level": row.nca_level,
                "confidence": row.confidence,
                "sample_detected": row.sample_detected,
            }
        )
    return {
        "scan_id": report.scan_id,
        "source_type": report.source_type,
        "source_name": report.source_name,
        "findings_count": len(rows),
        "tables": [
            {"table_name": table_name, "row_count": sum(item["count"] for item in findings), "findings": findings}
            for table_name, findings in grouped.items()
        ],
    }


async def get_dashboard_stats(session: AsyncSession, tenant_schema: str | None = None) -> dict:
    if not tenant_schema:
        raise ValueError("tenant_schema is required")
    scan_ids = select(ScanReportRecord.id).where(ScanReportRecord.tenant_schema == tenant_schema)
    scan_query = select(func.count()).select_from(ScanReportRecord).where(ScanReportRecord.tenant_schema == tenant_schema)
    finding_query = select(func.count()).select_from(ScanFindingRecord).where(ScanFindingRecord.scan_report_id.in_(scan_ids))
    high_query = select(func.count()).select_from(ScanFindingRecord).where(ScanFindingRecord.nca_level >= 3, ScanFindingRecord.scan_report_id.in_(scan_ids))
    total_scans = (await session.execute(scan_query)).scalar_one()
    pii_found = (await session.execute(finding_query)).scalar_one()
    high_risk = (await session.execute(high_query)).scalar_one()
    score = 100.0 if high_risk == 0 else max(35.0, 100.0 - min(high_risk * 8.0, 65.0))
    return {
        "total_scans": total_scans,
        "pii_found": pii_found,
        "compliance_score": round(score, 1),
        "agents_connected": 1 if total_scans else 0,
        "high_risk_findings": high_risk,
    }
