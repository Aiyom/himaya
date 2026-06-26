import pytest

from src.compliance.frameworks.ecc import ECC_CONTROLS
from src.compliance.scorer import ComplianceScorer
from src.models import AuditFinding, AuditResult


@pytest.fixture
def all_pass_findings() -> list[AuditResult]:
    return [
        AuditResult(
            auditor="encryption",
            findings=[
                AuditFinding("encryption", "ssl_enabled", "pass", "info", "", {}, ["ECC 2-3-2"]),
                AuditFinding("encryption", "pgcrypto_available", "pass", "info", "", {}, ["ECC 2-3-1"]),
                AuditFinding("encryption", "ssl_min_version", "pass", "info", "", {}, ["ECC 2-3-3"]),
            ],
        ),
        AuditResult(
            auditor="access",
            findings=[
                AuditFinding("access", "superuser_accounts", "pass", "info", "", {}, ["ECC 2-2-1"]),
                AuditFinding("access", "password_encryption", "pass", "info", "", {}, ["ECC 2-2-3"]),
            ],
        ),
        AuditResult(
            auditor="config",
            findings=[
                AuditFinding("config", "audit_logging", "pass", "info", "", {}, ["ECC 2-6-1"]),
                AuditFinding("config", "listen_addresses", "pass", "info", "", {}, ["ECC 2-1-3"]),
            ],
        ),
        AuditResult("backup", [AuditFinding("backup", "wal_archiving", "pass", "info", "", {}, ["ECC 2-8-1"])]),
        AuditResult("network", [AuditFinding("network", "pg_hba_rules", "pass", "info", "", {}, ["ECC 2-5-1"])]),
        AuditResult("cve", [AuditFinding("cve", "db_version", "info", "info", "", {}, ["ECC 2-4-1"])]),
    ]


def test_scorer_100_percent(all_pass_findings):
    score = ComplianceScorer().calculate(all_pass_findings, ECC_CONTROLS)
    assert score.score_percent == 100.0
    assert score.failed == 0


def test_scorer_partial():
    findings = [
        AuditResult(
            auditor="encryption",
            findings=[
                AuditFinding("encryption", "ssl_enabled", "fail", "critical", "", {}, ["ECC 2-3-2"]),
                AuditFinding("encryption", "pgcrypto_available", "pass", "info", "", {}, ["ECC 2-3-1"]),
            ],
        ),
    ]
    score = ComplianceScorer().calculate(findings, ECC_CONTROLS)
    assert score.passed >= 1
    assert score.failed >= 1
    assert 0 < score.score_percent < 100


def test_scorer_returns_framework_name():
    score = ComplianceScorer().calculate([], ECC_CONTROLS, framework_name="ECC-1:2018")
    assert score.framework == "ECC-1:2018"


def test_scorer_counts_totals():
    score = ComplianceScorer().calculate([], ECC_CONTROLS)
    assert score.total_controls == len(ECC_CONTROLS)
