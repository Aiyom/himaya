from app.agent_api.schemas import (
    ComplianceReportPayload,
    HeartbeatPayload,
    RemediationRequestPayload,
    RemediationResultPayload,
)


def test_compliance_report_payload_accepts_audit_history():
    report = ComplianceReportPayload(
        agent_id="agent-1",
        timestamp="2026-06-27T00:00:00Z",
        frameworks=[
            {
                "framework": "NCA ECC-1:2018",
                "total_controls": 10,
                "automatable": 10,
                "manual": 0,
                "passed": 4,
                "failed": 6,
                "score_percent": 40,
            }
        ],
        audit_findings=[
            {
                "auditor": "encryption",
                "check_name": "ssl_enabled",
                "status": "fail",
                "severity": "critical",
                "detail": "SSL disabled",
                "evidence": {"ssl": "off"},
                "controls": ["ECC 2-3-2"],
            }
        ],
    )

    assert report.frameworks[0].failed == 6
    assert report.audit_findings[0].check_name == "ssl_enabled"


def test_heartbeat_payload_keeps_metadata_only():
    heartbeat = HeartbeatPayload(
        agent_id="agent-1",
        timestamp="2026-06-27T00:00:00Z",
        metrics={"database_reachable": True, "active_connections": 1},
    )

    assert heartbeat.metrics["database_reachable"] is True


def test_remediation_payloads_validate_approval_contract():
    request = RemediationRequestPayload.model_validate(
        {
            "id": "0e334e2a-a1ed-44fc-a1c2-075f4e544b63",
            "agent_id": "agent",
            "finding": {
                "auditor": "config",
                "check_name": "statement_timeout",
                "status": "fail",
                "severity": "warning",
                "detail": "statement_timeout = 0",
                "evidence": {},
                "controls": ["ECC 2-1-3"],
            },
            "remediation_type": "SET_STATEMENT_TIMEOUT",
            "risk_level": 1,
            "steps": [{"description": "Set timeout", "sql": "ALTER SYSTEM SET statement_timeout='5min';"}],
            "rollback_steps": [{"description": "Rollback", "sql": "ALTER SYSTEM SET statement_timeout='0';"}],
            "dry_run_result": "SQL validation OK",
            "impact": "Long queries are cancelled",
            "downtime_estimate": "0 seconds",
            "expected_after": "statement_timeout = 5min",
            "status": "pending_approval",
            "created_at": "2026-06-27T00:00:00+00:00",
            "expires_at": "2026-06-30T00:00:00+00:00",
        }
    )
    result = RemediationResultPayload.model_validate(
        {
            "request_id": request.id,
            "status": "success",
            "before": {},
            "after": {},
            "executed_at": "2026-06-27T00:01:00+00:00",
        }
    )
    assert request.risk_level == 1
    assert result.status == "success"
