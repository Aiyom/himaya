from __future__ import annotations

from pathlib import Path

from src.connectors.base import BaseConnector
from src.monitors.base import BaseMonitor

EXPORT_EXTENSIONS = {".csv", ".xlsx", ".xls", ".sql", ".dump", ".backup", ".bak"}


class ExportFileMonitor(BaseMonitor):
    def __init__(self, watch_paths: list[str] | None = None):
        self._watch_paths = [Path(path).expanduser() for path in (watch_paths or [])]
        self.available = bool(self._watch_paths)

    async def collect(self, connector: BaseConnector) -> list[dict]:
        del connector
        if not self._watch_paths:
            self.available = False
            return []

        events: list[dict] = []
        for root in self._watch_paths:
            if not root.exists():
                continue
            for path in root.rglob("*"):
                if not path.is_file() or path.suffix.lower() not in EXPORT_EXTENSIONS:
                    continue
                try:
                    stat = path.stat()
                except OSError:
                    continue
                events.append(
                    {
                        "path": str(path),
                        "extension": path.suffix.lower(),
                        "size_bytes": stat.st_size,
                        "modified_at": stat.st_mtime,
                    }
                )
        self.available = True
        return events
