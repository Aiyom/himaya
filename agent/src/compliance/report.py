from __future__ import annotations

import json
from dataclasses import asdict
from datetime import UTC, datetime

from src.compliance.frameworks.ecc import ECC_CONTROLS
from src.compliance.frameworks.ncnicc import NCNICC_CONTROLS
from src.compliance.frameworks.pdpl import PDPL_ARTICLES
from src.compliance.scorer import ComplianceScorer
from src.models import (
    AuditResult,
    ComplianceDelta,
    ComplianceReport,
    ControlResult,
    Recommendation,
    Risk,
)


def build_compliance_report(agent_id: str, audit_results: list[AuditResult]) -> ComplianceReport:
    scorer = ComplianceScorer()
    frameworks = [
        scorer.calculate(audit_results, ECC_CONTROLS, "NCA ECC-1:2018"),
        scorer.calculate(audit_results, PDPL_ARTICLES, "Saudi PDPL"),
        scorer.calculate(audit_results, NCNICC_CONTROLS, "NCNICC-1:2025"),
    ]
    findings = [finding for result in audit_results for finding in result.findings]
    control_results = [
        ControlResult(
            control_id=", ".join(finding.controls),
            title=finding.check_name,
            status="pass" if finding.status in ("pass", "info") else "fail",
            evidence=finding.evidence,
            remediation_hint=None if finding.status in ("pass", "info") else finding.detail,
        )
        for finding in findings
    ]
    failed = [finding for finding in findings if finding.status not in ("pass", "info")]
    top_risks = [
        Risk(
            control_id=", ".join(finding.controls),
            severity=finding.severity,
            detail=finding.detail,
        )
        for finding in failed
        if finding.severity in ("critical", "high")
    ]
    recommendations = [
        Recommendation(
            control_id=", ".join(finding.controls),
            action=finding.detail,
            priority=finding.severity,
        )
        for finding in failed
    ]
    checked_scores = [score.score_percent for score in frameworks if score.passed + score.failed > 0]
    current_score = round(sum(checked_scores) / len(checked_scores), 1) if checked_scores else 0.0
    return ComplianceReport(
        agent_id=agent_id,
        timestamp=datetime.now(UTC).isoformat(),
        frameworks=frameworks,
        audit_findings=findings,
        control_results=control_results,
        top_risks=top_risks,
        recommendations=recommendations,
        delta=ComplianceDelta(current_score=current_score),
    )


def serialize_compliance_report(report: ComplianceReport) -> str:
    data = asdict(report)
    data["signature"] = ""
    return json.dumps(data, ensure_ascii=False, default=str)
