from __future__ import annotations

from src.connectors.base import BaseConnector
from src.monitors.base import BaseMonitor


class AccessMonitor(BaseMonitor):
    async def collect(self, connector: BaseConnector) -> list[dict]:
        try:
            rows = await connector.execute_query(
                "SELECT pid, usename, client_addr, application_name, state, query, query_start "
                "FROM pg_stat_activity WHERE datname = current_database() AND state != 'idle'"
            )
        except Exception:
            rows = []

        return [
            {
                "pid": row.get("pid"),
                "usename": row.get("usename"),
                "client_addr": str(row.get("client_addr", "")),
                "application_name": row.get("application_name", ""),
                "state": row.get("state", ""),
                "query": row.get("query", ""),
            }
            for row in rows
        ]
