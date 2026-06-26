from __future__ import annotations

import re

from src.auditors.base import BaseAuditor
from src.connectors.base import BaseConnector
from src.models import AuditFinding, AuditResult

EOL_VERSIONS = {9, 10, 11, 12}


def parse_pg_version(version_string: str) -> dict:
    match = re.search(r"PostgreSQL\s+(\d+)\.(\d+)", version_string)
    if match:
        return {"product": "postgresql", "major": int(match.group(1)), "minor": int(match.group(2)), "raw": version_string}
    match = re.search(r"(\d+)\.(\d+)", version_string)
    if match:
        return {"product": "unknown", "major": int(match.group(1)), "minor": int(match.group(2)), "raw": version_string}
    return {"product": "unknown", "major": 0, "minor": 0, "raw": version_string}


class CVEAuditor(BaseAuditor):
    async def audit(self, connector: BaseConnector) -> AuditResult:
        rows = await connector.execute_query("SELECT version()")
        raw = rows[0].get("version", "") if rows else ""
        version = parse_pg_version(raw)
        findings = [
            AuditFinding("cve", "db_version", "info", "info", f"Database version: {raw}", version, ["ECC 2-4-1"])
        ]
        if version["major"] in EOL_VERSIONS:
            findings.append(
                AuditFinding(
                    "cve",
                    "eol_version",
                    "fail",
                    "critical",
                    f"PostgreSQL {version['major']} is end-of-life - no security patches",
                    {"major": version["major"], "eol": True},
                    ["ECC 2-4-1"],
                )
            )
        return AuditResult(auditor="cve", findings=findings)

    def controls_covered(self) -> list[str]:
        return ["ECC 2-4-1", "NCNICC 4-1-1"]
