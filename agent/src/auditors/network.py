from __future__ import annotations

from src.auditors.base import BaseAuditor
from src.connectors.base import BaseConnector
from src.models import AuditFinding, AuditResult


class NetworkAuditor(BaseAuditor):
    async def audit(self, connector: BaseConnector) -> AuditResult:
        return AuditResult(
            auditor="network",
            findings=[
                await self._check_ssl_connections(connector),
                await self._check_pg_hba(connector),
                await self._check_open_networks(connector),
                await self._check_hostssl_enforcement(connector),
                self._firewall_review_required(),
            ],
        )

    def controls_covered(self) -> list[str]:
        return ["ECC 2-3-2", "ECC 2-5-1", "NCNICC 3-2-1"]

    async def _check_ssl_connections(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query(
                "SELECT usename, ssl FROM pg_stat_ssl JOIN pg_stat_activity USING (pid)"
            )
            non_ssl = [r["usename"] for r in rows if not r.get("ssl", False)]
            passed = len(non_ssl) == 0
            return AuditFinding(
                "network",
                "ssl_connections",
                "pass" if passed else "fail",
                "info" if passed else "critical",
                f"Non-SSL connections: {non_ssl}" if non_ssl else "All connections use SSL",
                {"non_ssl_users": non_ssl},
                ["ECC 2-3-2"],
            )
        except Exception as exc:
            return AuditFinding(
                "network", "ssl_connections", "error", "warning", str(exc), {}, ["ECC 2-3-2"]
            )

    async def _check_pg_hba(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query(
                "SELECT type, address, auth_method FROM pg_hba_file_rules"
            )
            insecure = [r for r in rows if r.get("auth_method") in ("trust", "password")]
            passed = len(insecure) == 0
            return AuditFinding(
                "network",
                "pg_hba_rules",
                "pass" if passed else "fail",
                "info" if passed else "critical",
                f"Insecure HBA rules: {len(insecure)}" if insecure else "All HBA rules secure",
                {"insecure_rules": insecure},
                ["ECC 2-5-1"],
            )
        except Exception as exc:
            return AuditFinding(
                "network", "pg_hba_rules", "error", "warning", str(exc), {}, ["ECC 2-5-1"]
            )

    async def _check_open_networks(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query(
                "SELECT type, address, auth_method FROM pg_hba_file_rules "
                "WHERE type LIKE 'host%' AND address IN ('0.0.0.0/0', '::0/0')"
            )
            return AuditFinding(
                "network",
                "open_network_access",
                "pass" if not rows else "fail",
                "info" if not rows else "critical",
                "No unrestricted host CIDRs"
                if not rows
                else f"Unrestricted host rules: {len(rows)}",
                {"open_rules": rows},
                ["ECC 2-5-1", "NCNICC 3-2-1"],
            )
        except Exception as exc:
            return AuditFinding(
                "network", "open_network_access", "error", "warning", str(exc), {}, ["ECC 2-5-1"]
            )

    async def _check_hostssl_enforcement(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query(
                "SELECT count(*) FILTER (WHERE type = 'hostssl')::int AS hostssl_rules, "
                "count(*) FILTER (WHERE type = 'host')::int AS plain_host_rules "
                "FROM pg_hba_file_rules WHERE type IN ('host', 'hostssl')"
            )
            row = rows[0] if rows else {}
            hostssl = int(row.get("hostssl_rules") or 0)
            plain = int(row.get("plain_host_rules") or 0)
            passed = hostssl > 0 and plain == 0
            return AuditFinding(
                "network",
                "hostssl_enforced",
                "pass" if passed else "fail",
                "info" if passed else "critical",
                f"hostssl rules: {hostssl}; plain host rules: {plain}",
                {"hostssl_rules": hostssl, "plain_host_rules": plain},
                ["ECC 2-3-2", "NCNICC 3-2-1"],
            )
        except Exception as exc:
            return AuditFinding(
                "network", "hostssl_enforced", "error", "warning", str(exc), {}, ["ECC 2-3-2"]
            )

    def _firewall_review_required(self) -> AuditFinding:
        return AuditFinding(
            "network",
            "host_firewall",
            "manual",
            "high",
            "Host/cloud firewall rules cannot be verified through a read-only database connection",
            {"automatable_from_database": False},
            ["ECC 2-5-1", "NCNICC 3-2-1"],
        )
