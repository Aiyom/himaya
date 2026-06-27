import pytest

from app.agent_api.schemas import ScanReport, ScanReportItem
from app.modules.discovery.service import store_scan_report


class FakeSession:
    def __init__(self):
        self.added = []

    def add(self, item):
        self.added.append(item)

    async def flush(self):
        for item in self.added:
            if getattr(item, "id", None) is None:
                item.id = "scan-report-id"


@pytest.mark.asyncio
async def test_store_scan_report_adds_report_and_findings():
    session = FakeSession()
    report = ScanReport(
        agent_id="agent-1",
        scan_id="scan-1",
        source_type="postgresql",
        source_name="clinic-db",
        hmac_signature="sig",
        findings=[
            ScanReportItem(
                table_name="patients",
                column_name="phone",
                pii_type="phone_sa",
                count=10,
                nca_level=3,
                sample_detected=True,
            )
        ],
    )
    record = await store_scan_report(session, report, "tenant_abc123", agent_id="trusted-agent")
    assert record.scan_id == "scan-1"
    assert record.agent_id == "trusted-agent"
    assert len(session.added) == 2
    assert session.added[1].pii_type == "phone_sa"


@pytest.mark.asyncio
async def test_store_nested_agent_report_flattens_pii_detections():
    session = FakeSession()
    report = ScanReport.model_validate(
        {
            "agent_id": "agent-1",
            "timestamp": "2026-06-26T10:00:00+00:00",
            "database_type": "postgresql",
            "database_version": "PostgreSQL 16.3",
            "tables": [
                {
                    "schema_name": "public",
                    "table_name": "patients",
                    "row_count": 100,
                    "columns": [
                        {
                            "column_name": "national_id",
                            "data_type": "varchar",
                            "pii_types": [
                                {
                                    "pii_type": "saudi_national_id",
                                    "detector": "regex",
                                    "confidence": 0.93,
                                    "match_count": 84,
                                    "sample_match_rate": 0.9,
                                    "nca_level": 4,
                                    "nca_category": "بيانات حساسة",
                                }
                            ],
                        }
                    ],
                }
            ],
            "summary": {
                "total_tables": 1,
                "total_columns": 1,
                "pii_columns_found": 1,
                "by_nca_level": {"4": 1},
                "by_pii_type": {"saudi_national_id": 1},
                "high_risk_tables": ["patients"],
            },
        }
    )

    record = await store_scan_report(
        session,
        report,
        "tenant_abc123",
        agent_id="trusted-agent",
        hmac_signature="signed",
    )

    assert record.source_type == "postgresql"
    assert record.hmac_signature == "signed"
    assert session.added[1].table_name == "public.patients"
    assert session.added[1].confidence == 0.93
