from unittest.mock import AsyncMock, MagicMock

import pytest

from src.audit_pipeline import AuditPipeline
from src.compliance.report import build_compliance_report, serialize_compliance_report
from src.models import AuditFinding, AuditResult


def sample_results() -> list[AuditResult]:
    return [
        AuditResult(
            auditor="encryption",
            findings=[
                AuditFinding(
                    auditor="encryption",
                    check_name="ssl_enabled",
                    status="fail",
                    severity="critical",
                    detail="SSL is disabled",
                    evidence={"ssl": "off"},
                    controls=["ECC 2-3-2"],
                ),
                AuditFinding(
                    auditor="encryption",
                    check_name="pgcrypto_available",
                    status="pass",
                    severity="info",
                    detail="pgcrypto available",
                    evidence={"pgcrypto": True},
                    controls=["ECC 2-3-1"],
                ),
            ],
        )
    ]


def test_build_compliance_report_contains_frameworks_and_risks():
    report = build_compliance_report("agent-1", sample_results())

    assert len(report.frameworks) == 3
    assert len(report.audit_findings) == 2
    assert report.top_risks[0].severity == "critical"
    assert report.recommendations[0].action == "SSL is disabled"
    assert '"audit_findings"' in serialize_compliance_report(report)


@pytest.mark.asyncio
async def test_audit_pipeline_signs_report():
    auditor = MagicMock()
    auditor.audit = AsyncMock(return_value=sample_results()[0])
    report = await AuditPipeline(
        connector=AsyncMock(),
        agent_id="agent-1",
        agent_key="test-agent-key",
        auditors=[auditor],
    ).run()

    assert len(report.signature) == 64
    auditor.audit.assert_awaited_once()
