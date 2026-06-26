import json

from src.models import ColumnScan, PIIDetection, TableScan
from src.report import build_scan_report, serialize_report


def _make_table_scan() -> TableScan:
    return TableScan(
        schema_name="public",
        table_name="customers",
        row_count=12400,
        columns=[
            ColumnScan(
                column_name="phone",
                data_type="varchar",
                pii_types=[
                    PIIDetection(
                        pii_type="phone_sa",
                        detector="regex",
                        confidence=0.85,
                        match_count=11000,
                        sample_match_rate=0.95,
                        nca_level=3,
                        nca_category="بيانات شخصية حساسة",
                    ),
                ],
            ),
            ColumnScan(
                column_name="national_id",
                data_type="varchar",
                pii_types=[
                    PIIDetection(
                        pii_type="saudi_national_id",
                        detector="regex",
                        confidence=0.92,
                        match_count=12300,
                        sample_match_rate=0.99,
                        nca_level=4,
                        nca_category="بيانات حساسة للغاية",
                    ),
                ],
            ),
            ColumnScan(column_name="created_at", data_type="timestamp", pii_types=[]),
        ],
    )


def test_build_scan_report():
    report = build_scan_report(
        agent_id="agent-001",
        database_type="postgresql",
        database_version="16.3",
        tables=[_make_table_scan()],
    )
    assert report.agent_id == "agent-001"
    assert report.summary.total_tables == 1
    assert report.summary.pii_columns_found == 2
    assert report.summary.by_nca_level[4] == 1
    assert report.summary.by_nca_level[3] == 1
    assert "customers" in report.summary.high_risk_tables


def test_serialize_report_is_valid_json():
    report = build_scan_report(
        agent_id="agent-001",
        database_type="postgresql",
        database_version="16.3",
        tables=[_make_table_scan()],
    )
    data = serialize_report(report)
    parsed = json.loads(data)
    assert parsed["agent_id"] == "agent-001"
    assert "tables" in parsed
    assert "summary" in parsed


def test_report_excludes_raw_data():
    report = build_scan_report(
        agent_id="agent-001",
        database_type="postgresql",
        database_version="16.3",
        tables=[_make_table_scan()],
    )
    data = serialize_report(report)
    assert "+966" not in data
    assert "1234567890" not in data
