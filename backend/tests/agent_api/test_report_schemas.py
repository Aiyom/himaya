from app.agent_api.schemas import ComplianceReportPayload, HeartbeatPayload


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
