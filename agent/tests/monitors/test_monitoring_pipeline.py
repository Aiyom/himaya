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
        if "information_schema.columns" in sql:
            return [
                {"table_schema": "public", "table_name": "customers", "column_name": "email"},
                *(
                    [{"table_schema": "public", "table_name": "customers", "column_name": "national_id"}]
                    if state["cycle"] == 2
                    else []
                ),
            ]
        return []

    connector.execute_query.side_effect = query
    monitor = ContinuousMonitor("agent-1")
    assert (await monitor.collect(connector)).events == []
    state["cycle"] = 2
    detected = await monitor.collect(connector)
    event_types = {event.event_type for event in detected.events}
    assert {
        "mass_select",
        "frequency",
        "wildcard_select",
        "tenantless_pii_read",
        "schema_pii_change",
        "privilege_escalation",
    } <= event_types
    assert all("SELECT" not in str(event.details) for event in detected.events)


@pytest.mark.asyncio
async def test_monitor_detects_export_sensitive_columns_and_pii_joins():
    state = {"cycle": 1}
    connector = AsyncMock()

    def query(sql, **kwargs):
        if "pg_stat_statements" in sql:
            sql_text = (
                "SELECT email, national_id FROM customers WHERE tenant_id = 1"
                if state["cycle"] == 1
                else "COPY (SELECT email, national_id FROM customers JOIN payments ON payments.customer_id = customers.id) TO '/tmp/export.csv'"
            )
            return [{
                "userid": 11,
                "user_name": "reporter",
                "query": sql_text,
                "calls": 1 if state["cycle"] == 1 else 3,
                "rows": 10 if state["cycle"] == 1 else 50_000,
            }]
        if "pg_stat_activity" in sql:
            return []
        if "FROM pg_roles WHERE" in sql:
            return []
        if "information_schema.columns" in sql:
            return [{"table_schema": "public", "table_name": "customers", "column_name": "national_id"}]
        return []

    connector.execute_query.side_effect = query
    monitor = ContinuousMonitor("agent-1")
    assert (await monitor.collect(connector)).events == []
    state["cycle"] = 2

    detected = await monitor.collect(connector)
    event_types = {event.event_type for event in detected.events}
    assert {"data_export", "sensitive_column_read", "tenantless_pii_read", "pii_table_join"} <= event_types
    assert all("export.csv" not in str(event.details) for event in detected.events)
