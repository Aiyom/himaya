from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import structlog

from src.connectors.base import BaseConnector
from src.models import AuditFinding, RemediationRequest, RemediationStep

logger = structlog.get_logger()

REMEDIATION_MAP: dict[str, dict] = {
    "ssl_enabled": {
        "type": "ENABLE_SSL",
        "risk_level": 3,
        "steps": [
            RemediationStep("Check current SSL status", "SHOW ssl;"),
            RemediationStep("Enable SSL", "ALTER SYSTEM SET ssl = on;"),
            RemediationStep("Reload config", "SELECT pg_reload_conf();"),
            RemediationStep("Verify SSL enabled", "SHOW ssl;"),
        ],
        "rollback": [
            RemediationStep("Disable SSL", "ALTER SYSTEM SET ssl = off;"),
            RemediationStep("Reload config", "SELECT pg_reload_conf();"),
        ],
        "impact": "Valid server certificates and a PostgreSQL restart may be required.",
        "downtime": "Planned restart may be required",
        "expected_after": "ssl = on",
    },
    "audit_logging": {
        "type": "ENABLE_AUDIT_LOG",
        "risk_level": 1,
        "steps": [
            RemediationStep("Enable audit logging", "ALTER SYSTEM SET log_statement = 'all';"),
            RemediationStep("Reload config", "SELECT pg_reload_conf();"),
        ],
        "rollback": [
            RemediationStep("Restore previous setting", "ALTER SYSTEM SET log_statement = 'none';"),
            RemediationStep("Reload config", "SELECT pg_reload_conf();"),
        ],
        "impact": "May increase log volume.",
        "downtime": "0 seconds",
        "expected_after": "log_statement = all",
    },
    "password_encryption": {
        "type": "SET_SCRAM_SHA256",
        "risk_level": 1,
        "steps": [
            RemediationStep("Set password encryption", "ALTER SYSTEM SET password_encryption = 'scram-sha-256';"),
            RemediationStep("Reload config", "SELECT pg_reload_conf();"),
        ],
        "rollback": [
            RemediationStep("Restore md5", "ALTER SYSTEM SET password_encryption = 'md5';"),
            RemediationStep("Reload config", "SELECT pg_reload_conf();"),
        ],
        "impact": "New passwords use scram-sha-256. Existing passwords unchanged until reset.",
        "downtime": "0 seconds",
        "expected_after": "password_encryption = scram-sha-256",
    },
    "statement_timeout": {
        "type": "SET_STATEMENT_TIMEOUT",
        "risk_level": 1,
        "steps": [
            RemediationStep("Set statement timeout", "ALTER SYSTEM SET statement_timeout = '5min';"),
            RemediationStep("Reload config", "SELECT pg_reload_conf();"),
        ],
        "rollback": [
            RemediationStep("Restore unlimited timeout", "ALTER SYSTEM SET statement_timeout = '0';"),
            RemediationStep("Reload config", "SELECT pg_reload_conf();"),
        ],
        "impact": "Queries exceeding five minutes will be cancelled.",
        "downtime": "0 seconds",
        "expected_after": "statement_timeout = 5min",
    },
    "log_connections": {
        "type": "ENABLE_CONNECTION_LOGGING",
        "risk_level": 1,
        "steps": [
            RemediationStep("Log connections", "ALTER SYSTEM SET log_connections = on;"),
            RemediationStep("Reload config", "SELECT pg_reload_conf();"),
        ],
        "rollback": [
            RemediationStep("Disable connection logging", "ALTER SYSTEM SET log_connections = off;"),
            RemediationStep("Reload config", "SELECT pg_reload_conf();"),
        ],
        "impact": "Slightly increased log volume.",
        "downtime": "0 seconds",
        "expected_after": "log_connections = on",
    },
    "log_disconnections": {
        "type": "ENABLE_DISCONNECTION_LOGGING",
        "risk_level": 1,
        "steps": [
            RemediationStep("Log disconnections", "ALTER SYSTEM SET log_disconnections = on;"),
            RemediationStep("Reload config", "SELECT pg_reload_conf();"),
        ],
        "rollback": [
            RemediationStep("Disable disconnection logging", "ALTER SYSTEM SET log_disconnections = off;"),
            RemediationStep("Reload config", "SELECT pg_reload_conf();"),
        ],
        "impact": "Slightly increased log volume.",
        "downtime": "0 seconds",
        "expected_after": "log_disconnections = on",
    },
    "slow_query_logging": {
        "type": "ENABLE_SLOW_QUERY_LOGGING",
        "risk_level": 1,
        "steps": [
            RemediationStep("Log slow queries", "ALTER SYSTEM SET log_min_duration_statement = '2s';"),
            RemediationStep("Reload config", "SELECT pg_reload_conf();"),
        ],
        "rollback": [
            RemediationStep("Disable slow query logging", "ALTER SYSTEM SET log_min_duration_statement = '-1';"),
            RemediationStep("Reload config", "SELECT pg_reload_conf();"),
        ],
        "impact": "Increased log volume for queries slower than two seconds.",
        "downtime": "0 seconds",
        "expected_after": "log_min_duration_statement = 2s",
    },
    "public_schema_create": {
        "type": "REVOKE_PUBLIC_SCHEMA_CREATE",
        "risk_level": 2,
        "steps": [RemediationStep("Revoke public CREATE", "REVOKE CREATE ON SCHEMA public FROM PUBLIC;")],
        "rollback": [RemediationStep("Restore public CREATE", "GRANT CREATE ON SCHEMA public TO PUBLIC;")],
        "impact": "Applications relying on implicit public schema object creation may need explicit grants.",
        "downtime": "0 seconds",
        "expected_after": "PUBLIC cannot create objects in public schema",
    },
}


class RemediationEngine:
    def __init__(self, agent_id: str):
        self._agent_id = agent_id

    def propose(self, finding: AuditFinding) -> RemediationRequest:
        now = datetime.now(UTC)
        mapping = REMEDIATION_MAP.get(finding.check_name)
        if mapping is None:
            return RemediationRequest(
                id=str(uuid4()),
                agent_id=self._agent_id,
                finding=finding,
                remediation_type="RECOMMENDATION_ONLY",
                risk_level=4,
                steps=[],
                rollback_steps=[],
                dry_run_result=None,
                impact="Manual review required",
                downtime_estimate="N/A",
                expected_after="",
                status="pending_approval",
                created_at=now.isoformat(),
                expires_at=(now + timedelta(hours=72)).isoformat(),
            )

        return RemediationRequest(
            id=str(uuid4()),
            agent_id=self._agent_id,
            finding=finding,
            remediation_type=mapping["type"],
            risk_level=mapping["risk_level"],
            steps=mapping["steps"],
            rollback_steps=mapping["rollback"],
            dry_run_result=None,
            impact=mapping["impact"],
            downtime_estimate=mapping["downtime"],
            expected_after=mapping["expected_after"],
            status="pending_approval",
            created_at=now.isoformat(),
            expires_at=(now + timedelta(hours=72)).isoformat(),
        )

    async def dry_run(self, request: RemediationRequest, connector: BaseConnector) -> str:
        if not request.steps:
            return "No steps to validate"
        try:
            for step in request.steps:
                sql = step.sql.upper()
                if sql.startswith("SHOW") or (sql.startswith("SELECT") and "PG_RELOAD_CONF" not in sql):
                    await connector.execute_query(step.sql)
            return "SQL validation OK - all read-only steps verified"
        except Exception as exc:
            return f"Dry-run failed: {exc}"

    async def execute(self, request: RemediationRequest, connector: BaseConnector) -> dict:
        mapping = REMEDIATION_MAP.get(request.finding.check_name)
        if mapping is None:
            return {"status": "failed", "error": "Remediation is not in the local allowlist"}
        if request.remediation_type != mapping["type"] or request.risk_level != mapping["risk_level"]:
            return {"status": "failed", "error": "Approved remediation does not match local policy"}
        # Never execute SQL received from SaaS. Materialize commands from the
        # versioned on-premise allowlist after approval metadata is verified.
        request.steps = list(mapping["steps"])
        request.rollback_steps = list(mapping["rollback"])
        try:
            for step in request.steps:
                logger.info("remediation_step", description=step.description)
                await connector.execute_query(step.sql)
            return {"status": "success", "before": {}, "after": {}}
        except Exception as exc:
            logger.error("remediation_failed", error=str(exc))
            await self.rollback(request, connector)
            return {"status": "rolled_back", "error": str(exc)}

    async def rollback(self, request: RemediationRequest, connector: BaseConnector) -> dict:
        try:
            for step in request.rollback_steps:
                logger.info("rollback_step", description=step.description)
                await connector.execute_query(step.sql)
            return {"status": "rolled_back"}
        except Exception as exc:
            logger.error("rollback_failed", error=str(exc))
            return {"status": "rollback_failed", "error": str(exc)}
