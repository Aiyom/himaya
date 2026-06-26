from src.models import (
    AuditFinding,
    AuditResult,
    ColumnScan,
    ComplianceReport,
    ControlResult,
    FrameworkScore,
    MonitorEvent,
    PIIDetection,
    PIIMatch,
    RemediationRequest,
    RemediationResult,
    RemediationStep,
    ScanReport,
    ScanSummary,
    TableInfo,
    TableScan,
)


def test_pii_match_creation():
    match = PIIMatch(
        pii_type="saudi_national_id",
        detector="regex",
        confidence=0.95,
    )
    assert match.pii_type == "saudi_national_id"
    assert match.detector == "regex"
    assert match.confidence == 0.95


def test_table_info():
    info = TableInfo(
        schema_name="public",
        table_name="customers",
        row_count=12400,
        columns=["id", "phone", "email"],
    )
    assert info.row_count == 12400
    assert len(info.columns) == 3


def test_scan_report_summary():
    summary = ScanSummary(
        total_tables=10,
        total_columns=45,
        pii_columns_found=7,
        by_nca_level={4: 2, 3: 3, 2: 1, 1: 1},
        by_pii_type={"phone_sa": 3, "saudi_national_id": 2, "email": 2},
        high_risk_tables=["customers", "employees"],
    )
    assert summary.pii_columns_found == 7
    assert summary.by_nca_level[4] == 2
    assert len(summary.high_risk_tables) == 2


def test_audit_finding():
    finding = AuditFinding(
        auditor="encryption",
        check_name="ssl_enabled",
        status="fail",
        severity="critical",
        detail="SSL is disabled",
        evidence={"ssl": "off"},
        controls=["ECC 2-3-2"],
    )
    assert finding.status == "fail"
    assert "ECC 2-3-2" in finding.controls


def test_monitor_event():
    event = MonitorEvent(
        agent_id="agent-001",
        timestamp="2026-06-26T02:00:00Z",
        event_type="mass_select",
        severity="critical",
        risk_score=85,
        details={"user": "dev_mike", "table": "customers", "rows_accessed": 37200},
        related_controls=["ECC 2-2-3"],
        recommended_action="Review query legitimacy",
        signature="",
    )
    assert event.risk_score == 85
    assert event.severity == "critical"


def test_remediation_request():
    req = RemediationRequest(
        id="req-001",
        agent_id="agent-001",
        finding=AuditFinding(
            auditor="config",
            check_name="ssl_enabled",
            status="fail",
            severity="critical",
            detail="SSL disabled",
            evidence={},
            controls=["ECC 2-3-2"],
        ),
        remediation_type="ENABLE_SSL",
        risk_level=1,
        steps=[RemediationStep(description="Enable SSL", sql="ALTER SYSTEM SET ssl = on;")],
        rollback_steps=[RemediationStep(description="Disable SSL", sql="ALTER SYSTEM SET ssl = off;")],
        dry_run_result=None,
        impact="Config reload required",
        downtime_estimate="0 seconds",
        expected_after="ssl = on",
        status="pending_approval",
        created_at="2026-06-26T02:00:00Z",
        expires_at="2026-06-29T02:00:00Z",
        approved_by=None,
        approved_at=None,
    )
    assert req.status == "pending_approval"
    assert len(req.steps) == 1
    assert len(req.rollback_steps) == 1


def test_report_types_imported():
    assert AuditResult
    assert ColumnScan
    assert ComplianceReport
    assert ControlResult
    assert FrameworkScore
    assert PIIDetection
    assert RemediationResult
    assert ScanReport
    assert TableScan
