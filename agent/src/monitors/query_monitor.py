from __future__ import annotations

from src.connectors.base import BaseConnector
from src.monitors.base import BaseMonitor


class QueryMonitor(BaseMonitor):
    def __init__(self, pii_tables: list[str] | None = None):
        self._pii_tables = [table.lower() for table in (pii_tables or [])]
        self.available = False

    async def collect(self, connector: BaseConnector) -> list[dict]:
        try:
            rows = await connector.execute_query(
                "SELECT userid, query, calls, rows, total_exec_time, mean_exec_time "
                "FROM pg_stat_statements ORDER BY calls DESC LIMIT 100"
            )
            self.available = True
        except Exception:
            self.available = False
            rows = []

        events = []
        for row in rows:
            query = row.get("query", "")
            query_l = query.lower()
            if self._pii_tables and not any(table in query_l for table in self._pii_tables):
                continue
            events.append(
                {
                    "userid": row.get("userid"),
                    "query": query,
                    "calls": row.get("calls", 0),
                    "rows": row.get("rows", 0),
                    "total_exec_time": row.get("total_exec_time", 0),
                    "mean_exec_time": row.get("mean_exec_time", 0),
                }
            )
        return events
