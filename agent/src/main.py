from __future__ import annotations

import asyncio

import structlog

from src.auth.client import AuthClient
from src.config import Settings
from src.connectors.base import BaseConnector
from src.connectors.filesystem import FilesystemConnector
from src.connectors.mysql import MySQLConnector
from src.connectors.postgresql import PostgreSQLConnector
from src.detectors.regex_detector import RegexDetector
from src.detectors.secrets_detector import SecretsDetector
from src.pipeline import DiscoveryPipeline
from src.report import serialize_report
from src.sync.sender import Sender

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


async def run_scan() -> None:
    logger.info("himaya_agent_start", version="0.1.0")
    components = create_agent_components()
    connector = components["connector"]
    settings = components["settings"]
    logger.info("agent_configured", connector=type(connector).__name__)

    await connector.connect()
    try:
        pipeline = DiscoveryPipeline(
            connector=connector,
            detectors=components["detectors"],
            agent_id="authenticated-agent",
            agent_key=settings.himaya_agent_key,
        )
        report = await pipeline.run()
        payload = serialize_report(report)
        sender = Sender(settings.himaya_api_url, components["auth_client"])
        if not await sender.send_scan_report(payload, report.signature):
            raise RuntimeError("Failed to send scan report to Himaya")
        logger.info(
            "scan_uploaded",
            tables=report.summary.total_tables,
            columns=report.summary.total_columns,
            pii_columns=report.summary.pii_columns_found,
            pii_types=report.summary.by_pii_type,
        )
    finally:
        await connector.close()


def main() -> None:
    asyncio.run(run_scan())


if __name__ == "__main__":
    main()
