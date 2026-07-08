from __future__ import annotations

import os

from pydantic_settings import BaseSettings


class ScanTarget:
    def __init__(
        self,
        type: str,
        host: str,
        port: int,
        db: str,
        user: str,
        password: str,
        ssl: str = "prefer",
        remediation_user: str | None = None,
        remediation_password: str | None = None,
    ):
        self.type = type
        self.host = host
        self.port = port
        self.db = db
        self.user = user
        self.password = password
        self.ssl = ssl
        self.remediation_user = remediation_user
        self.remediation_password = remediation_password


class Settings(BaseSettings):
    himaya_api_url: str
    himaya_agent_key: str

    scan_schedule: str = "0 2 * * *"
    monitor_interval: int = 60
    agent_mode: str = "daemon"
    offline_cache_path: str = "/var/lib/himaya/offline-cache.db"
    client_timezone: str = "UTC"
    business_hours_start: int = 8
    business_hours_end: int = 18
    export_watch_paths: str = ""

    model_config = {"env_prefix": "", "case_sensitive": False}

    @property
    def scan_targets(self) -> list[ScanTarget]:
        simple = os.environ.get("DB_HOST")
        if simple:
            return [
                ScanTarget(
                    type=os.environ.get("DB_TYPE", "postgresql"),
                    host=simple,
                    port=int(os.environ.get("DB_PORT", "5432")),
                    db=os.environ.get("DB_NAME", ""),
                    user=os.environ.get("DB_USER", ""),
                    password=os.environ.get("DB_PASS", ""),
                    ssl=os.environ.get("DB_SSL", "prefer"),
                    remediation_user=os.environ.get("DB_REMEDIATION_USER"),
                    remediation_password=os.environ.get("DB_REMEDIATION_PASS"),
                )
            ]

        targets = []
        idx = 1
        while True:
            prefix = f"SCAN_TARGET_{idx}_"
            target_type = os.environ.get(f"{prefix}TYPE")
            if target_type is None:
                break
            targets.append(
                ScanTarget(
                    type=target_type,
                    host=os.environ.get(f"{prefix}HOST", "localhost"),
                    port=int(os.environ.get(f"{prefix}PORT", "5432")),
                    db=os.environ.get(f"{prefix}DB", ""),
                    user=os.environ.get(f"{prefix}USER", ""),
                    password=os.environ.get(f"{prefix}PASSWORD", ""),
                    ssl=os.environ.get(f"{prefix}SSL", "prefer"),
                    remediation_user=os.environ.get(f"REMEDIATION_TARGET_{idx}_USER"),
                    remediation_password=os.environ.get(f"REMEDIATION_TARGET_{idx}_PASSWORD"),
                )
            )
            idx += 1
        return targets

    @property
    def export_paths(self) -> list[str]:
        return [item.strip() for item in self.export_watch_paths.split(",") if item.strip()]
