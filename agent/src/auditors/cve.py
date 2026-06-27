from __future__ import annotations

import re

from src.auditors.base import BaseAuditor
from src.connectors.base import BaseConnector
from src.models import AuditFinding, AuditResult

CATALOG_UPDATED_AT = "2026-06-27"
CURRENT_MINORS = {14: 23, 15: 18, 16: 14, 17: 10, 18: 4}
EOL_VERSIONS = {9, 10, 11, 12, 13}
SECURITY_FIXES_14 = [
    {"fixed_minor": 20, "cves": ["CVE-2025-12817", "CVE-2025-12818"]},
    {
        "fixed_minor": 21,
        "cves": [
            "CVE-2026-2003",
            "CVE-2026-2004",
            "CVE-2026-2005",
            "CVE-2026-2006",
        ],
    },
    {
        "fixed_minor": 23,
        "cves": [
            "CVE-2026-6472",
            "CVE-2026-6473",
            "CVE-2026-6474",
            "CVE-2026-6475",
            "CVE-2026-6477",
            "CVE-2026-6478",
            "CVE-2026-6479",
            "CVE-2026-6637",
            "CVE-2026-6638",
        ],
    },
]


def parse_pg_version(version_string: str) -> dict:
    match = re.search(r"PostgreSQL\s+(\d+)\.(\d+)", version_string)
    if match:
        return {
            "product": "postgresql",
            "major": int(match.group(1)),
            "minor": int(match.group(2)),
            "raw": version_string,
        }
    match = re.search(r"(\d+)\.(\d+)", version_string)
    if match:
        return {
            "product": "unknown",
            "major": int(match.group(1)),
            "minor": int(match.group(2)),
            "raw": version_string,
        }
    return {"product": "unknown", "major": 0, "minor": 0, "raw": version_string}


class CVEAuditor(BaseAuditor):
    async def audit(self, connector: BaseConnector) -> AuditResult:
        try:
            rows = await connector.execute_query("SELECT version()")
            raw = rows[0].get("version", "") if rows else ""
            version = parse_pg_version(raw)
        except Exception as exc:
            return AuditResult(
                auditor="cve",
                findings=[
                    AuditFinding(
                        "cve", "db_version", "error", "warning", str(exc), {}, ["ECC 2-4-1"]
                    )
                ],
            )

        major = version["major"]
        minor = version["minor"]
        current_minor = CURRENT_MINORS.get(major)
        eol = major in EOL_VERSIONS or (major and current_minor is None)
        behind = max((current_minor or minor) - minor, 0)
        known_cves = []
        if major == 14:
            known_cves = [
                cve
                for release in SECURITY_FIXES_14
                if minor < release["fixed_minor"]
                for cve in release["cves"]
            ]
        current = not eol and behind == 0
        evidence = {
            **version,
            "eol": eol,
            "current_minor": current_minor,
            "minor_releases_behind": behind,
            "known_cves": known_cves,
            "catalog_updated_at": CATALOG_UPDATED_AT,
            "catalog_source": "postgresql.org/support/security",
        }
        findings = [
            AuditFinding(
                "cve",
                "db_version",
                "pass" if current else "fail",
                "info" if current else "critical" if eol or known_cves else "high",
                (
                    f"PostgreSQL {major}.{minor} is current"
                    if current
                    else f"PostgreSQL {major}.{minor}; current security minor is {major}.{current_minor}"
                    if current_minor
                    else f"PostgreSQL {major}.{minor} is unsupported"
                ),
                evidence,
                ["ECC 2-4-1", "NCNICC 4-1-1"],
            )
        ]
        if eol:
            findings.append(
                AuditFinding(
                    "cve",
                    "eol_version",
                    "fail",
                    "critical",
                    f"PostgreSQL {major} is end-of-life - no security patches",
                    {"major": major, "eol": True},
                    ["ECC 2-4-1"],
                )
            )
        if known_cves:
            findings.append(
                AuditFinding(
                    "cve",
                    "known_vulnerabilities",
                    "fail",
                    "critical",
                    f"Upgrade required: {len(known_cves)} known CVEs are fixed in newer PostgreSQL 14 minors",
                    {"cves": known_cves, "upgrade_to": f"14.{current_minor}"},
                    ["ECC 2-4-1", "NCNICC 4-1-1"],
                )
            )
        return AuditResult(auditor="cve", findings=findings)

    def controls_covered(self) -> list[str]:
        return ["ECC 2-4-1", "NCNICC 4-1-1"]
