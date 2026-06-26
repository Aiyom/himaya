from __future__ import annotations

import structlog

from src.auth.client import AuthClient
from src.config import Settings
from src.connectors.base import BaseConnector
from src.connectors.filesystem import FilesystemConnector
from src.connectors.mysql import MySQLConnector
from src.connectors.postgresql import PostgreSQLConnector
from src.detectors.regex_detector import RegexDetector
from src.detectors.secrets_detector import SecretsDetector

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


def main() -> None:
    logger.info("himaya_agent_start", version="0.1.0")
    components = create_agent_components()
    logger.info("agent_configured", connector=type(components["connector"]).__name__)


if __name__ == "__main__":
    main()
