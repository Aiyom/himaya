from __future__ import annotations

from src.auditors.base import BaseAuditor
from src.connectors.base import BaseConnector
from src.models import AuditFinding, AuditResult


class ConfigAuditor(BaseAuditor):
    async def audit(self, connector: BaseConnector) -> AuditResult:
        return AuditResult(
            auditor="config",
            findings=[
                await self._check_audit_logging(connector),
                await self._check_pgaudit(connector),
                await self._check_listen_addresses(connector),
                await self._check_statement_timeout(connector),
                await self._check_log_connections(connector),
                await self._check_log_disconnections(connector),
                await self._check_slow_query_logging(connector),
            ],
        )

    def controls_covered(self) -> list[str]:
        return ["ECC 2-6-1", "ECC 2-1-3"]

    async def _check_audit_logging(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query("SHOW log_statement")
            value = rows[0].get("setting", rows[0].get("log_statement", "none")) if rows else "none"
            passed = value in ("all", "mod", "ddl")
            return AuditFinding(
                "config",
                "audit_logging",
                "pass" if passed else "fail",
                "info" if passed else "high",
                f"log_statement = {value}",
                {"log_statement": value},
                ["ECC 2-6-1"],
            )
        except Exception as exc:
            return AuditFinding(
                "config", "audit_logging", "error", "warning", str(exc), {}, ["ECC 2-6-1"]
            )

    async def _check_pgaudit(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query(
                "SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname = 'pgaudit') AS exists"
            )
            available = rows[0].get("exists", False) if rows else False
            return AuditFinding(
                "config",
                "pgaudit_extension",
                "pass" if available else "fail",
                "info" if available else "warning",
                f"pgaudit {'installed' if available else 'NOT installed'}",
                {"pgaudit": available},
                ["ECC 2-6-1"],
            )
        except Exception as exc:
            return AuditFinding(
                "config", "pgaudit_extension", "error", "warning", str(exc), {}, ["ECC 2-6-1"]
            )

    async def _check_listen_addresses(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query("SHOW listen_addresses")
            value = (
                rows[0].get("setting", rows[0].get("listen_addresses", "localhost"))
                if rows
                else "localhost"
            )
            passed = value != "*"
            return AuditFinding(
                "config",
                "listen_addresses",
                "pass" if passed else "fail",
                "info" if passed else "critical",
                f"listen_addresses = {value}",
                {"listen_addresses": value},
                ["ECC 2-1-3"],
            )
        except Exception as exc:
            return AuditFinding(
                "config", "listen_addresses", "error", "warning", str(exc), {}, ["ECC 2-1-3"]
            )

    async def _check_statement_timeout(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query("SHOW statement_timeout")
            value = rows[0].get("setting", rows[0].get("statement_timeout", "0")) if rows else "0"
            passed = value != "0"
            return AuditFinding(
                "config",
                "statement_timeout",
                "pass" if passed else "fail",
                "info" if passed else "warning",
                f"statement_timeout = {value}",
                {"statement_timeout": value},
                ["ECC 2-1-3"],
            )
        except Exception as exc:
            return AuditFinding(
                "config", "statement_timeout", "error", "warning", str(exc), {}, ["ECC 2-1-3"]
            )

    async def _check_boolean_setting(
        self,
        connector: BaseConnector,
        setting: str,
        check_name: str,
    ) -> AuditFinding:
        try:
            rows = await connector.execute_query(f"SHOW {setting}")
            value = rows[0].get("setting", rows[0].get(setting, "off")) if rows else "off"
            passed = str(value).lower() == "on"
            return AuditFinding(
                "config",
                check_name,
                "pass" if passed else "fail",
                "info" if passed else "warning",
                f"{setting} = {value}",
                {setting: value},
                ["ECC 2-6-1"],
            )
        except Exception as exc:
            return AuditFinding(
                "config", check_name, "error", "warning", str(exc), {}, ["ECC 2-6-1"]
            )

    async def _check_log_connections(self, connector: BaseConnector) -> AuditFinding:
        return await self._check_boolean_setting(connector, "log_connections", "log_connections")

    async def _check_log_disconnections(self, connector: BaseConnector) -> AuditFinding:
        return await self._check_boolean_setting(
            connector, "log_disconnections", "log_disconnections"
        )

    async def _check_slow_query_logging(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query("SHOW log_min_duration_statement")
            value = (
                rows[0].get("setting", rows[0].get("log_min_duration_statement", "-1"))
                if rows
                else "-1"
            )
            passed = value not in ("-1", "-1ms")
            return AuditFinding(
                "config",
                "slow_query_logging",
                "pass" if passed else "fail",
                "info" if passed else "warning",
                f"log_min_duration_statement = {value}",
                {"log_min_duration_statement": value},
                ["ECC 2-6-1"],
            )
        except Exception as exc:
            return AuditFinding(
                "config", "slow_query_logging", "error", "warning", str(exc), {}, ["ECC 2-6-1"]
            )
