from __future__ import annotations

from src.auditors.base import BaseAuditor
from src.connectors.base import BaseConnector
from src.models import AuditFinding, AuditResult


class EncryptionAuditor(BaseAuditor):
    async def audit(self, connector: BaseConnector) -> AuditResult:
        return AuditResult(
            auditor="encryption",
            findings=[
                await self._check_ssl(connector),
                await self._check_pgcrypto(connector),
                await self._check_ssl_version(connector),
            ],
        )

    def controls_covered(self) -> list[str]:
        return ["ECC 2-3-1", "ECC 2-3-2", "PDPL art-14", "NCNICC 3-1-1"]

    async def _check_ssl(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query("SHOW ssl")
            value = rows[0].get("setting", rows[0].get("ssl", "off")) if rows else "off"
            passed = value.lower() == "on"
            return AuditFinding(
                auditor="encryption",
                check_name="ssl_enabled",
                status="pass" if passed else "fail",
                severity="info" if passed else "critical",
                detail=f"SSL is {'enabled' if passed else 'DISABLED'}",
                evidence={"ssl": value},
                controls=["ECC 2-3-2"],
            )
        except Exception as exc:
            return AuditFinding("encryption", "ssl_enabled", "error", "warning", str(exc), {}, ["ECC 2-3-2"])

    async def _check_pgcrypto(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query(
                "SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname = 'pgcrypto') AS exists"
            )
            available = rows[0].get("exists", False) if rows else False
            return AuditFinding(
                auditor="encryption",
                check_name="pgcrypto_available",
                status="pass" if available else "fail",
                severity="info" if available else "warning",
                detail=f"pgcrypto {'available' if available else 'NOT installed'}",
                evidence={"pgcrypto": available},
                controls=["ECC 2-3-1"],
            )
        except Exception as exc:
            return AuditFinding("encryption", "pgcrypto_available", "error", "warning", str(exc), {}, ["ECC 2-3-1"])

    async def _check_ssl_version(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query("SHOW ssl_min_protocol_version")
            value = (
                rows[0].get(
                    "setting",
                    rows[0].get("ssl_min_protocol_version", "unknown"),
                )
                if rows
                else "unknown"
            )
            passed = value in ("TLSv1.2", "TLSv1.3")
            return AuditFinding(
                auditor="encryption",
                check_name="ssl_min_version",
                status="pass" if passed else "fail",
                severity="info" if passed else "high",
                detail=f"SSL min version: {value}",
                evidence={"ssl_min_protocol_version": value},
                controls=["ECC 2-3-2"],
            )
        except Exception as exc:
            return AuditFinding("encryption", "ssl_min_version", "error", "warning", str(exc), {}, ["ECC 2-3-2"])
