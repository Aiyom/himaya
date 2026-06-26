from __future__ import annotations

import json
from dataclasses import asdict
from datetime import UTC, datetime

from src.models import ScanReport, ScanSummary, TableScan


def build_scan_report(
    agent_id: str,
    database_type: str,
    database_version: str,
    tables: list[TableScan],
) -> ScanReport:
    by_nca: dict[int, int] = {}
    by_type: dict[str, int] = {}
    pii_columns = 0
    high_risk: list[str] = []

    for table in tables:
        has_high_risk = False
        for col in table.columns:
            if col.pii_types:
                pii_columns += 1
            for detection in col.pii_types:
                by_nca[detection.nca_level] = by_nca.get(detection.nca_level, 0) + 1
                by_type[detection.pii_type] = by_type.get(detection.pii_type, 0) + 1
                if detection.nca_level >= 3:
                    has_high_risk = True
        if has_high_risk:
            high_risk.append(table.table_name)

    summary = ScanSummary(
        total_tables=len(tables),
        total_columns=sum(len(t.columns) for t in tables),
        pii_columns_found=pii_columns,
        by_nca_level=by_nca,
        by_pii_type=by_type,
        high_risk_tables=high_risk,
    )

    return ScanReport(
        agent_id=agent_id,
        timestamp=datetime.now(UTC).isoformat(),
        database_type=database_type,
        database_version=database_version,
        tables=tables,
        summary=summary,
    )


def serialize_report(report: ScanReport, include_signature: bool = False) -> str:
    data = asdict(report)
    if not include_signature:
        data["signature"] = ""
    return json.dumps(data, ensure_ascii=False, default=str)
