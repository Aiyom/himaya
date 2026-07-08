from __future__ import annotations

import asyncio
import json
from dataclasses import asdict
from datetime import UTC, datetime

import structlog

from src.auth.client import AuthClient
from src.audit_pipeline import AuditPipeline
from src.compliance.report import serialize_compliance_report
from src.config import Settings
from src.connectors.base import BaseConnector
from src.connectors.filesystem import FilesystemConnector
from src.connectors.mysql import MySQLConnector
from src.connectors.postgresql import PostgreSQLConnector
from src.detectors.ner_detector import ArabicNERDetector
from src.detectors.regex_detector import RegexDetector
from src.detectors.secrets_detector import SecretsDetector
from src.monitoring_pipeline import ContinuousMonitor
from src.models import AuditFinding, RemediationRequest, RemediationStep
from src.pipeline import DiscoveryPipeline
from src.remediation.engine import RemediationEngine
from src.report import serialize_report
from src.scheduler.daemon import AgentDaemon
from src.sync.offline_cache import OfflineCache
from src.sync.sender import Sender
from src.sync.signing import derive_signing_key, sign_payload

logger = structlog.get_logger()
_continuous_monitor: ContinuousMonitor | None = None


def create_agent_components(include_detectors: bool = True) -> dict:
    settings = Settings()
    if not settings.scan_targets:
        raise ValueError("No scan targets configured")

    target = settings.scan_targets[0]
    connector: BaseConnector
    if target.type == "postgresql":
        connector = PostgreSQLConnector(
            host=target.host,
            port=target.port,
            db=target.db,
            user=target.user,
            password=target.password,
            ssl=target.ssl,
        )
    elif target.type == "mysql":
        connector = MySQLConnector(
            host=target.host,
            port=target.port,
            db=target.db,
            user=target.user,
            password=target.password,
        )
    elif target.type == "filesystem":
        connector = FilesystemConnector(paths=[target.host])
    else:
        raise ValueError(f"Unsupported target type: {target.type}")

    return {
        "connector": connector,
        "detectors": (
            [RegexDetector(), ArabicNERDetector(), SecretsDetector()]
            if include_detectors
            else []
        ),
        "auth_client": AuthClient(
            api_url=settings.himaya_api_url,
            agent_key=settings.himaya_agent_key,
        ),
        "offline_cache": OfflineCache(
            db_path=settings.offline_cache_path,
            encryption_key=settings.himaya_agent_key,
        ),
        "settings": settings,
    }


async def run_full_cycle() -> None:
    components = create_agent_components()
    connector = components["connector"]
    settings = components["settings"]
    sender = Sender(
        settings.himaya_api_url,
        components["auth_client"],
        components["offline_cache"],
    )
    logger.info("full_cycle_start", connector=type(connector).__name__)

    await connector.connect()
    try:
        discovery_pipeline = DiscoveryPipeline(
            connector=connector,
            detectors=components["detectors"],
            agent_id="authenticated-agent",
            agent_key=settings.himaya_agent_key,
        )
        discovery_report = await discovery_pipeline.run()
        discovery_payload = serialize_report(discovery_report)
        if not await sender.send_scan_report(discovery_payload, discovery_report.signature):
            raise RuntimeError("Failed to send scan report to Himaya")
        logger.info(
            "scan_uploaded",
            tables=discovery_report.summary.total_tables,
            columns=discovery_report.summary.total_columns,
            pii_columns=discovery_report.summary.pii_columns_found,
            pii_types=discovery_report.summary.by_pii_type,
        )

        audit_report = await AuditPipeline(
            connector=connector,
            agent_id="authenticated-agent",
            agent_key=settings.himaya_agent_key,
            discovery_report=discovery_report,
        ).run()
        audit_payload = serialize_compliance_report(audit_report)
        if not await sender.send_compliance_report(audit_payload, audit_report.signature):
            raise RuntimeError("Failed to send compliance report to Himaya")
        logger.info(
            "compliance_uploaded",
            frameworks={item.framework: item.score_percent for item in audit_report.frameworks},
            findings=len(audit_report.audit_findings),
        )
        remediation_engine = RemediationEngine(agent_id="authenticated-agent")
        proposals = 0
        signing_key = derive_signing_key(settings.himaya_agent_key)
        for finding in audit_report.audit_findings:
            if finding.status != "fail":
                continue
            remediation = remediation_engine.propose(finding)
            remediation.dry_run_result = await remediation_engine.dry_run(remediation, connector)
            remediation_payload = json.dumps(asdict(remediation), ensure_ascii=False)
            remediation_signature = sign_payload(remediation_payload, signing_key)
            if await sender.send_remediation_request(remediation_payload, remediation_signature):
                proposals += 1
        logger.info("remediation_proposals_uploaded", count=proposals)
    finally:
        await connector.close()


async def run_monitor_cycle() -> None:
    global _continuous_monitor
    components = create_agent_components(include_detectors=False)
    connector = components["connector"]
    settings = components["settings"]
    await connector.connect()
    try:
        if _continuous_monitor is None:
            _continuous_monitor = ContinuousMonitor(
                agent_id="authenticated-agent",
                client_timezone=settings.client_timezone,
                business_hours=(settings.business_hours_start, settings.business_hours_end),
                export_watch_paths=settings.export_paths,
            )
        cycle = await _continuous_monitor.collect(connector)
        signing_key = derive_signing_key(settings.himaya_agent_key)
        sender = Sender(
            settings.himaya_api_url,
            components["auth_client"],
            components["offline_cache"],
        )
        for event in cycle.events:
            event_payload = json.dumps(asdict(event), ensure_ascii=False)
            event_signature = sign_payload(event_payload, signing_key)
            if not await sender.send_event(event_payload, event_signature):
                raise RuntimeError("Failed to send monitoring event to Himaya")
        payload = json.dumps(
            {
                "agent_id": "authenticated-agent",
                "timestamp": datetime.now(UTC).isoformat(),
                "metrics": cycle.metrics,
            },
            ensure_ascii=False,
        )
        signature = sign_payload(payload, signing_key)
        if not await sender.send_heartbeat(payload, signature):
            raise RuntimeError("Failed to send heartbeat to Himaya")
        logger.info(
            "heartbeat_uploaded",
            tracked_queries=cycle.metrics["tracked_queries"],
            active_connections=cycle.metrics["active_connections"],
            events=len(cycle.events),
        )
    finally:
        await connector.close()
    await run_approved_remediation(settings, sender)


async def run_approved_remediation(settings: Settings, sender: Sender) -> None:
    target = settings.scan_targets[0]
    if not target.remediation_user or not target.remediation_password:
        return
    if target.type != "postgresql":
        logger.warning("remediation_connector_unsupported", target_type=target.type)
        return
    approved = await sender.get_approved_remediations()
    if not approved:
        return
    item = approved[0]
    connector = PostgreSQLConnector(
        host=target.host,
        port=target.port,
        db=target.db,
        user=target.remediation_user,
        password=target.remediation_password,
        ssl=target.ssl,
    )
    request = RemediationRequest(
        id=item["id"],
        agent_id="authenticated-agent",
        finding=AuditFinding(**item["finding"]),
        remediation_type=item["remediation_type"],
        risk_level=item["risk_level"],
        steps=[RemediationStep(**step) for step in item["steps"]],
        rollback_steps=[RemediationStep(**step) for step in item["rollback_steps"]],
        dry_run_result=None,
        impact=item["impact"],
        downtime_estimate=item["downtime_estimate"],
        expected_after=item["expected_after"],
        status="approved",
        created_at="",
        expires_at=item["expires_at"],
    )
    await connector.connect()
    try:
        result = await RemediationEngine("authenticated-agent").execute(request, connector)
    finally:
        await connector.close()
    result_payload = json.dumps(
        {
            "request_id": request.id,
            "status": result["status"],
            "before": result.get("before", {}),
            "after": result.get("after", {}),
            "error": result.get("error"),
            "executed_at": datetime.now(UTC).isoformat(),
            "signature": "",
        },
        ensure_ascii=False,
    )
    signature = sign_payload(result_payload, derive_signing_key(settings.himaya_agent_key))
    if not await sender.send_remediation_result(result_payload, signature):
        raise RuntimeError("Failed to send remediation result to Himaya")


async def run_daemon() -> None:
    settings = Settings()
    await run_full_cycle()
    await run_monitor_cycle()
    daemon = AgentDaemon(
        scan_schedule=settings.scan_schedule,
        monitor_interval=settings.monitor_interval,
        scan_callback=run_full_cycle,
        monitor_callback=run_monitor_cycle,
    )
    daemon.setup()
    daemon.start()
    try:
        await asyncio.Event().wait()
    finally:
        daemon.stop()


async def run_agent() -> None:
    settings = Settings()
    logger.info("himaya_agent_start", version="0.1.0", mode=settings.agent_mode)
    if settings.agent_mode == "daemon":
        await run_daemon()
    else:
        await run_full_cycle()


def main() -> None:
    asyncio.run(run_agent())


if __name__ == "__main__":
    main()
