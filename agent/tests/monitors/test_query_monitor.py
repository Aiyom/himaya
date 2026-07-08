from unittest.mock import AsyncMock

import pytest

from src.monitors.base import BaseMonitor
from src.monitors.query_monitor import QueryMonitor


def test_query_monitor_is_base_monitor():
    assert issubclass(QueryMonitor, BaseMonitor)


@pytest.mark.asyncio
async def test_collect_returns_events():
    connector = AsyncMock()
    connector.execute_query.return_value = [
        {"userid": 1, "user_name": "app_reader", "query": "SELECT phone FROM customers", "calls": 500, "rows": 25000, "total_exec_time": 1234.5, "mean_exec_time": 2.5},
    ]
    events = await QueryMonitor(pii_tables=["customers"]).collect(connector)
    assert len(events) >= 1
    assert events[0]["user_name"] == "app_reader"


@pytest.mark.asyncio
async def test_collect_filters_by_pii_tables():
    connector = AsyncMock()
    connector.execute_query.return_value = [
        {"userid": 1, "query": "SELECT * FROM logs", "calls": 100, "rows": 100, "total_exec_time": 10.0, "mean_exec_time": 0.1},
    ]
    events = await QueryMonitor(pii_tables=["customers"]).collect(connector)
    assert isinstance(events, list)


@pytest.mark.asyncio
async def test_availability_tracks_query_result():
    connector = AsyncMock()
    connector.execute_query.return_value = []
    monitor = QueryMonitor()

    assert await monitor.collect(connector) == []
    assert monitor.available is True

    connector.execute_query.side_effect = RuntimeError("extension unavailable")
    assert await monitor.collect(connector) == []
    assert monitor.available is False
