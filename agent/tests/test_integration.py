from unittest.mock import AsyncMock

import pytest

from src.auditors.access import AccessAuditor
from src.auditors.config_auditor import ConfigAuditor
from src.auditors.encryption import EncryptionAuditor
from src.compliance.frameworks.ecc import ECC_CONTROLS
from src.compliance.scorer import ComplianceScorer
from src.detectors.regex_detector import RegexDetector
from src.detectors.secrets_detector import SecretsDetector
from src.models import AuditFinding, TableInfo
from src.monitors.alert_pipeline import AlertPipeline
from src.monitors.anomaly_detector import AccessProfile, AnomalyDetector, calculate_risk_score
from src.pipeline import DiscoveryPipeline
from src.remediation.engine import RemediationEngine
from src.report import serialize_report
from src.sync.signing import derive_signing_key, verify_signature


@pytest.fixture
def mock_connector():
    conn = AsyncMock()
    conn.list_tables.return_value = [
        TableInfo("public", "customers", 12400, ["id", "phone", "national_id", "email", "created_at"]),
    ]
    conn.count_pattern.return_value = 11000
    conn.sample_rows.return_value = ["+966501234567", "+966559876543", "user@example.com", "1234567890", "normal text"]
    conn.execute_query.side_effect = lambda sql, **kw: (
        [{"version": "PostgreSQL 16.3"}] if "version" in sql else
        [{"setting": "off"}] if "ssl" in sql.lower() and "ssl_min" not in sql.lower() else
        [{"exists": False}] if "pgcrypto" in sql else
        [{"setting": "TLSv1.2"}] if "ssl_min" in sql else
        [{"setting": "none"}] if "log_statement" in sql else
        [{"exists": False}] if "pgaudit" in sql else
        [{"setting": "localhost"}] if "listen_addresses" in sql else
        [{"setting": "30s"}] if "statement_timeout" in sql else
        [{"setting": "scram-sha-256"}] if "password_encryption" in sql else
        [] if "rolsuper" in sql else
        [{"setting": "off"}] if "archive_mode" in sql else
        []
    )
    return conn


@pytest.mark.asyncio
async def test_full_discovery_pipeline(mock_connector):
    pipeline = DiscoveryPipeline(mock_connector, [RegexDetector(), SecretsDetector()], "agent-integration", "hk_live_integration_test_key")
    report = await pipeline.run()
    assert report.agent_id == "agent-integration"
    assert report.database_type == "postgresql"
    assert report.summary.total_tables == 1
    assert report.summary.pii_columns_found > 0
    assert len(report.signature) == 64
    payload = serialize_report(report)
    assert verify_signature(
        payload,
        report.signature,
        derive_signing_key("hk_live_integration_test_key"),
    )
    assert "+966501234567" not in payload
    assert "1234567890" not in payload


@pytest.mark.asyncio
async def test_full_audit_pipeline(mock_connector):
    enc_result = await EncryptionAuditor().audit(mock_connector)
    acc_result = await AccessAuditor().audit(mock_connector)
    cfg_result = await ConfigAuditor().audit(mock_connector)
    score = ComplianceScorer().calculate([enc_result, acc_result, cfg_result], ECC_CONTROLS, framework_name="ECC-1:2018")
    assert score.framework == "ECC-1:2018"
    assert 0 <= score.score_percent <= 100
    assert score.passed + score.failed > 0


def test_full_anomaly_pipeline():
    profile = AccessProfile(
        user="app_user",
        table="customers",
        typical_hours=list(range(8, 18)),
        max_row_count_seen=50,
        columns_accessed={"phone", "email"},
        source_ips={"10.0.1.5"},
    )
    detector = AnomalyDetector(profiles={"app_user:customers": profile})
    pipeline = AlertPipeline(agent_id="agent-integration")
    anomalies = detector.check_query("app_user", "customers", 37200, 3, ["national_id"], "10.0.1.99", 4)
    assert len(anomalies) >= 3
    for anomaly in anomalies:
        event = pipeline.build_event(anomaly, calculate_risk_score(anomaly))
        assert event.agent_id == "agent-integration"
        assert event.risk_score > 0


@pytest.mark.asyncio
async def test_full_remediation_pipeline(mock_connector):
    finding = AuditFinding("encryption", "ssl_enabled", "fail", "critical", "SSL disabled", {"ssl": "off"}, ["ECC 2-3-2"])
    engine = RemediationEngine(agent_id="agent-integration")
    request = engine.propose(finding)
    assert request.remediation_type == "ENABLE_SSL"
    assert request.status == "pending_approval"
    assert len(request.steps) >= 2
    assert len(request.rollback_steps) >= 1
    dry = await engine.dry_run(request, mock_connector)
    assert "ok" in dry.lower() or "valid" in dry.lower()
    mock_connector.execute_query.return_value = [{"result": "ok"}]
    result = await engine.execute(request, mock_connector)
    assert result["status"] in ("success", "rolled_back")
