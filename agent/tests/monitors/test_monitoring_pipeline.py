from unittest.mock import AsyncMock

import pytest

from src.monitoring_pipeline import ContinuousMonitor


@pytest.mark.asyncio
async def test_monitor_builds_baseline_then_detects_metadata_only_anomalies():
    state = {"cycle": 1}
    connector = AsyncMock()

    def query(sql, **kwargs):
        if "pg_stat_statements" in sql:
            return [{
                "userid": 10, "user_name": "app", "query": "SELECT * FROM customers",
                "calls": 1 if state["cycle"] == 1 else 700,
                "rows": 1 if state["cycle"] == 1 else 20_000,
            }]
        if "pg_stat_activity" in sql:
            return [{"usename": "app", "client_addr": "10.0.0.5", "application_name": "api"}]
        if "FROM pg_roles WHERE" in sql:
            return [{
                "rolname": "app", "rolsuper": False,
                "rolcreaterole": state["cycle"] == 2,
                "rolcreatedb": False, "rolbypassrls": False,
            }]
        return []

    connector.execute_query.side_effect = query
    monitor = ContinuousMonitor("agent-1")
    assert (await monitor.collect(connector)).events == []
    state["cycle"] = 2
    detected = await monitor.collect(connector)
    event_types = {event.event_type for event in detected.events}
    assert {"mass_select", "frequency", "wildcard_select", "privilege_escalation"} <= event_types
    assert all("SELECT" not in str(event.details) for event in detected.events)
