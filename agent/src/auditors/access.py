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
                await self._check_elevated_roles(connector),
                await self._check_public_schema_create(connector),
                await self._check_public_table_grants(connector),
                await self._check_rls_coverage(connector),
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
            return AuditFinding(
                "access", "superuser_accounts", "error", "warning", str(exc), {}, ["ECC 2-2-1"]
            )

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
            return AuditFinding(
                "access", "password_encryption", "error", "warning", str(exc), {}, ["ECC 2-2-3"]
            )

    async def _check_elevated_roles(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query(
                "SELECT rolname, rolcreaterole, rolcreatedb, rolbypassrls FROM pg_roles "
                "WHERE rolcanlogin AND rolname <> 'postgres' "
                "AND (rolcreaterole OR rolcreatedb OR rolbypassrls)"
            )
            names = [row["rolname"] for row in rows]
            return AuditFinding(
                "access",
                "elevated_login_roles",
                "pass" if not rows else "fail",
                "info" if not rows else "high",
                "No elevated login roles" if not rows else f"Elevated login roles: {names}",
                {"roles": rows},
                ["ECC 2-2-1", "ECC 2-2-3"],
            )
        except Exception as exc:
            return AuditFinding(
                "access", "elevated_login_roles", "error", "warning", str(exc), {}, ["ECC 2-2-1"]
            )

    async def _check_public_schema_create(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query(
                "SELECT has_schema_privilege('public', 'public', 'CREATE') AS public_create"
            )
            allowed = bool(rows and rows[0].get("public_create"))
            return AuditFinding(
                "access",
                "public_schema_create",
                "fail" if allowed else "pass",
                "high" if allowed else "info",
                "PUBLIC can create objects in public schema"
                if allowed
                else "PUBLIC schema CREATE is revoked",
                {"public_create": allowed},
                ["ECC 2-2-3", "NCNICC 2-2-1"],
            )
        except Exception as exc:
            return AuditFinding(
                "access", "public_schema_create", "error", "warning", str(exc), {}, ["ECC 2-2-3"]
            )

    async def _check_public_table_grants(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query(
                "SELECT table_schema, table_name, privilege_type FROM information_schema.table_privileges "
                "WHERE grantee = 'PUBLIC' AND table_schema NOT IN ('pg_catalog', 'information_schema')"
            )
            return AuditFinding(
                "access",
                "public_table_grants",
                "pass" if not rows else "fail",
                "info" if not rows else "high",
                "No table privileges granted to PUBLIC"
                if not rows
                else f"PUBLIC table grants: {len(rows)}",
                {"grants": rows},
                ["ECC 2-2-3", "PDPL art-14"],
            )
        except Exception as exc:
            return AuditFinding(
                "access", "public_table_grants", "error", "warning", str(exc), {}, ["ECC 2-2-3"]
            )

    async def _check_rls_coverage(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query(
                "SELECT count(*)::int AS total_tables, "
                "count(*) FILTER (WHERE c.relrowsecurity)::int AS rls_tables "
                "FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
                "WHERE c.relkind IN ('r', 'p') "
                "AND n.nspname NOT IN ('pg_catalog', 'information_schema') "
                "AND n.nspname NOT LIKE 'pg_toast%'"
            )
            total = rows[0].get("total_tables", 0) if rows else 0
            protected = rows[0].get("rls_tables", 0) if rows else 0
            passed = total == 0 or protected == total
            return AuditFinding(
                "access",
                "row_level_security",
                "pass" if passed else "fail",
                "info" if passed else "warning",
                f"RLS enabled on {protected} of {total} application tables",
                {"total_tables": total, "rls_tables": protected},
                ["PDPL art-14", "NCNICC 2-2-1"],
            )
        except Exception as exc:
            return AuditFinding(
                "access", "row_level_security", "error", "warning", str(exc), {}, ["PDPL art-14"]
            )
