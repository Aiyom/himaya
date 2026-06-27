from __future__ import annotations

from src.auditors.base import BaseAuditor
from src.connectors.base import BaseConnector
from src.models import AuditFinding, AuditResult


class BackupAuditor(BaseAuditor):
    async def audit(self, connector: BaseConnector) -> AuditResult:
        return AuditResult(auditor="backup", findings=[await self._check_wal_archiving(connector)])

    def controls_covered(self) -> list[str]:
        return ["ECC 2-8-1", "NCNICC 5-1-1"]

    async def _check_wal_archiving(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query("SHOW archive_mode")
            value = (
                rows[0].get("setting", rows[0].get("archive_mode", "off"))
                if rows
                else "off"
            )
            passed = value == "on"
            return AuditFinding("backup", "wal_archiving", "pass" if passed else "fail", "info" if passed else "high", f"WAL archiving: {value}", {"archive_mode": value}, ["ECC 2-8-1"])
        except Exception as exc:
            return AuditFinding("backup", "wal_archiving", "error", "warning", str(exc), {}, ["ECC 2-8-1"])
