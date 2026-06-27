from __future__ import annotations

import asyncio
import json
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
from src.detectors.regex_detector import RegexDetector
from src.detectors.secrets_detector import SecretsDetector
from src.monitors.access_monitor import AccessMonitor
from src.monitors.query_monitor import QueryMonitor
from src.pipeline import DiscoveryPipeline
from src.report import serialize_report
from src.scheduler.daemon import AgentDaemon
from src.sync.sender import Sender
from src.sync.signing import derive_signing_key, sign_payload

logger = structlog.get_logger()


def create_agent_components() -> dict:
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
        "detectors": [RegexDetector(), SecretsDetector()],
        "auth_client": AuthClient(
            api_url=settings.himaya_api_url,
            agent_key=settings.himaya_agent_key,
        ),
        "settings": settings,
    }


async def run_full_cycle() -> None:
    components = create_agent_components()
    connector = components["connector"]
    settings = components["settings"]
    sender = Sender(settings.himaya_api_url, components["auth_client"])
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
        ).run()
        audit_payload = serialize_compliance_report(audit_report)
        if not await sender.send_compliance_report(audit_payload, audit_report.signature):
            raise RuntimeError("Failed to send compliance report to Himaya")
        logger.info(
            "compliance_uploaded",
            frameworks={item.framework: item.score_percent for item in audit_report.frameworks},
            findings=len(audit_report.audit_findings),
        )
    finally:
        await connector.close()


async def run_monitor_cycle() -> None:
    components = create_agent_components()
    connector = components["connector"]
    settings = components["settings"]
    await connector.connect()
    try:
        query_monitor = QueryMonitor()
        query_events = await query_monitor.collect(connector)
        access_events = await AccessMonitor().collect(connector)
        payload = json.dumps(
            {
                "agent_id": "authenticated-agent",
                "timestamp": datetime.now(UTC).isoformat(),
                "metrics": {
                    "database_reachable": True,
                    "tracked_queries": len(query_events),
                    "active_connections": len(access_events),
                    "query_monitor_available": query_monitor.available,
                },
            },
            ensure_ascii=False,
        )
        signature = sign_payload(payload, derive_signing_key(settings.himaya_agent_key))
        sender = Sender(settings.himaya_api_url, components["auth_client"])
        if not await sender.send_heartbeat(payload, signature):
            raise RuntimeError("Failed to send heartbeat to Himaya")
        logger.info(
            "heartbeat_uploaded",
            tracked_queries=len(query_events),
            active_connections=len(access_events),
        )
    finally:
        await connector.close()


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
