from __future__ import annotations

from src.auditors.base import BaseAuditor
from src.connectors.base import BaseConnector
from src.models import AuditFinding, AuditResult


class AccessAuditor(BaseAuditor):
    async def audit(self, connector: BaseConnector) -> AuditResult:
        return AuditResult(
            auditor="access",
            findings=[
                await self._check_superusers(connector),
                await self._check_password_encryption(connector),
            ],
        )

    def controls_covered(self) -> list[str]:
        return ["ECC 2-2-1", "ECC 2-2-3", "PDPL art-14", "NCNICC 2-2-1"]

    async def _check_superusers(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query(
                "SELECT rolname FROM pg_roles WHERE rolsuper = true AND rolname != 'postgres'"
            )
            extra = [r["rolname"] for r in rows]
            passed = len(extra) == 0
            return AuditFinding(
                "access",
                "superuser_accounts",
                "pass" if passed else "fail",
                "info" if passed else "high",
                f"Extra superusers: {extra}" if extra else "No extra superusers",
                {"extra_superusers": extra},
                ["ECC 2-2-1"],
            )
        except Exception as exc:
            return AuditFinding("access", "superuser_accounts", "error", "warning", str(exc), {}, ["ECC 2-2-1"])

    async def _check_password_encryption(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query("SHOW password_encryption")
            value = (
                rows[0].get("setting", rows[0].get("password_encryption", "unknown"))
                if rows
                else "unknown"
            )
            passed = value == "scram-sha-256"
            return AuditFinding(
                "access",
                "password_encryption",
                "pass" if passed else "fail",
                "info" if passed else "high",
                f"Password encryption: {value}",
                {"password_encryption": value},
                ["ECC 2-2-3"],
            )
        except Exception as exc:
            return AuditFinding("access", "password_encryption", "error", "warning", str(exc), {}, ["ECC 2-2-3"])
