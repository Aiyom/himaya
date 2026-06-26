from unittest.mock import AsyncMock

import pytest

from src.auditors.network import NetworkAuditor


def test_controls_covered():
    assert "ECC 2-3-2" in NetworkAuditor().controls_covered()


@pytest.mark.asyncio
async def test_all_ssl_connections_pass():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: [{"usename": "app", "ssl": True}] if "pg_stat_ssl" in sql else [{"auth_method": "scram-sha-256"}]
    result = await NetworkAuditor().audit(connector)
    finding = next(f for f in result.findings if f.check_name == "ssl_connections")
    assert finding.status == "pass"


@pytest.mark.asyncio
async def test_non_ssl_connection_fail():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: [{"usename": "app", "ssl": False}] if "pg_stat_ssl" in sql else [{"auth_method": "scram-sha-256"}]
    result = await NetworkAuditor().audit(connector)
    finding = next(f for f in result.findings if f.check_name == "ssl_connections")
    assert finding.status == "fail"


@pytest.mark.asyncio
async def test_trust_auth_critical():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: [{"usename": "app", "ssl": True}] if "pg_stat_ssl" in sql else [{"auth_method": "trust"}]
    result = await NetworkAuditor().audit(connector)
    finding = next(f for f in result.findings if f.check_name == "pg_hba_rules")
    assert finding.status == "fail"
    assert finding.severity == "critical"
