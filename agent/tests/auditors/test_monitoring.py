from unittest.mock import AsyncMock

import pytest

from src.auditors.monitoring import MonitoringAuditor


@pytest.mark.asyncio
async def test_monitoring_passes_when_extension_is_installed_and_preloaded():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: (
        [{"installed": True}]
        if "pg_extension" in sql
        else [{"shared_preload_libraries": "pg_stat_statements"}]
        if "shared_preload_libraries" in sql
        else [{"visible_sessions": 2}]
    )
    result = await MonitoringAuditor().audit(connector)
    findings = {finding.check_name: finding for finding in result.findings}
    assert findings["data_flow_monitoring"].status == "pass"
    assert findings["anomaly_detection"].status == "pass"


@pytest.mark.asyncio
async def test_monitoring_fails_when_query_telemetry_is_unavailable():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: (
        [{"installed": False}]
        if "pg_extension" in sql
        else [{"shared_preload_libraries": ""}]
        if "shared_preload_libraries" in sql
        else [{"visible_sessions": 1}]
    )
    result = await MonitoringAuditor().audit(connector)
    finding = next(f for f in result.findings if f.check_name == "data_flow_monitoring")
    assert finding.status == "fail"
