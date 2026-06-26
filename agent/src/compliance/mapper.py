from __future__ import annotations

from src.models import AuditFinding, AuditResult


def map_findings_to_controls(audit_results: list[AuditResult]) -> dict[str, AuditFinding]:
    lookup: dict[str, AuditFinding] = {}
    for result in audit_results:
        for finding in result.findings:
            lookup[finding.check_name] = finding
    return lookup
