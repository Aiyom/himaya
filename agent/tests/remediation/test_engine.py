from unittest.mock import AsyncMock

import pytest

from src.models import AuditFinding, RemediationStep
from src.remediation.engine import RemediationEngine


@pytest.fixture
def ssl_finding() -> AuditFinding:
    return AuditFinding("encryption", "ssl_enabled", "fail", "critical", "SSL disabled", {"ssl": "off"}, ["ECC 2-3-2"])


def test_propose_generates_plan(ssl_finding):
    request = RemediationEngine(agent_id="agent-001").propose(ssl_finding)
    assert request.status == "pending_approval"
    assert request.remediation_type == "ENABLE_SSL"
    assert len(request.steps) > 0
    assert len(request.rollback_steps) > 0
    assert request.risk_level == 3


def test_propose_unknown_finding():
    finding = AuditFinding("unknown", "unknown_check", "fail", "high", "Unknown issue", {}, [])
    request = RemediationEngine(agent_id="agent-001").propose(finding)
    assert request.remediation_type == "RECOMMENDATION_ONLY"
    assert request.risk_level == 4


def test_propose_has_expiry(ssl_finding):
    request = RemediationEngine(agent_id="agent-001").propose(ssl_finding)
    assert request.expires_at > request.created_at


def test_high_risk_ssl_requires_separate_approval_path(ssl_finding):
    request = RemediationEngine(agent_id="agent-001").propose(ssl_finding)
    assert request.risk_level == 3


def test_propose_safe_statement_timeout_fix():
    finding = AuditFinding("config", "statement_timeout", "fail", "warning", "disabled", {}, [])
    request = RemediationEngine(agent_id="agent-001").propose(finding)
    assert request.remediation_type == "SET_STATEMENT_TIMEOUT"
    assert request.risk_level == 1


@pytest.mark.asyncio
async def test_dry_run_validates_sql(ssl_finding):
    connector = AsyncMock()
    connector.execute_query.return_value = [{"result": "ok"}]
    request = RemediationEngine(agent_id="agent-001").propose(ssl_finding)
    result = await RemediationEngine(agent_id="agent-001").dry_run(request, connector)
    assert "valid" in result.lower() or "ok" in result.lower()


@pytest.mark.asyncio
async def test_execute_ignores_cloud_provided_sql(ssl_finding):
    connector = AsyncMock()
    request = RemediationEngine(agent_id="agent-001").propose(ssl_finding)
    request.steps = [RemediationStep("malicious", "DROP DATABASE production;")]

    result = await RemediationEngine(agent_id="agent-001").execute(request, connector)

    assert result["status"] == "success"
    executed = [call.args[0] for call in connector.execute_query.await_args_list]
    assert "DROP DATABASE production;" not in executed
    assert executed == [step.sql for step in RemediationEngine("agent-001").propose(ssl_finding).steps]


@pytest.mark.asyncio
async def test_execute_rejects_unknown_remediation():
    connector = AsyncMock()
    finding = AuditFinding("unknown", "unknown_check", "fail", "high", "Unknown", {}, [])
    request = RemediationEngine("agent-001").propose(finding)

    result = await RemediationEngine("agent-001").execute(request, connector)

    assert result["status"] == "failed"
    connector.execute_query.assert_not_awaited()
