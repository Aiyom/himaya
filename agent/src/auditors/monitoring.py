from __future__ import annotations

from src.auditors.base import BaseAuditor
from src.connectors.base import BaseConnector
from src.models import AuditFinding, AuditResult


class MonitoringAuditor(BaseAuditor):
    async def audit(self, connector: BaseConnector) -> AuditResult:
        return AuditResult(
            auditor="monitoring",
            findings=[
                await self._check_query_monitoring(connector),
                await self._check_activity_monitoring(connector),
            ],
        )

    def controls_covered(self) -> list[str]:
        return ["ECC 2-6-1", "PDPL art-10", "PDPL art-19"]

    async def _check_query_monitoring(self, connector: BaseConnector) -> AuditFinding:
        try:
            extensions = await connector.execute_query(
                "SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname = 'pg_stat_statements') AS installed"
            )
            preload = await connector.execute_query("SHOW shared_preload_libraries")
            installed = bool(extensions and extensions[0].get("installed"))
            value = (
                preload[0].get("setting", preload[0].get("shared_preload_libraries", ""))
                if preload
                else ""
            )
            loaded = "pg_stat_statements" in str(value)
            passed = installed and loaded
            return AuditFinding(
                "monitoring",
                "data_flow_monitoring",
                "pass" if passed else "fail",
                "info" if passed else "high",
                "Query telemetry is active"
                if passed
                else "pg_stat_statements is not installed and preloaded",
                {"installed": installed, "preloaded": loaded},
                ["PDPL art-10", "ECC 2-6-1"],
            )
        except Exception as exc:
            return AuditFinding(
                "monitoring",
                "data_flow_monitoring",
                "error",
                "warning",
                str(exc),
                {},
                ["PDPL art-10"],
            )

    async def _check_activity_monitoring(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query(
                "SELECT count(*)::int AS visible_sessions FROM pg_stat_activity WHERE datname = current_database()"
            )
            visible = int(rows[0].get("visible_sessions") or 0) if rows else 0
            passed = visible > 0
            return AuditFinding(
                "monitoring",
                "anomaly_detection",
                "pass" if passed else "fail",
                "info" if passed else "high",
                f"Activity telemetry visible; sessions: {visible}"
                if passed
                else "No activity telemetry visible",
                {"visible_sessions": visible},
                ["PDPL art-19", "ECC 2-6-1"],
            )
        except Exception as exc:
            return AuditFinding(
                "monitoring", "anomaly_detection", "error", "warning", str(exc), {}, ["PDPL art-19"]
            )
