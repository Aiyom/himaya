from unittest.mock import AsyncMock

import pytest

from src.auditors.config_auditor import ConfigAuditor


def test_controls_covered():
    assert "ECC 2-6-1" in ConfigAuditor().controls_covered()


@pytest.mark.asyncio
async def test_audit_logging_enabled():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: (
        [{"setting": "all"}] if "log_statement" in sql else [{"exists": True}] if "pgaudit" in sql else [{"setting": "localhost"}] if "listen_addresses" in sql else [{"setting": "30s"}]
    )
    result = await ConfigAuditor().audit(connector)
    finding = next(f for f in result.findings if f.check_name == "audit_logging")
    assert finding.status == "pass"


@pytest.mark.asyncio
async def test_audit_logging_disabled():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: (
        [{"setting": "none"}] if "log_statement" in sql else [{"exists": False}] if "pgaudit" in sql else [{"setting": "localhost"}] if "listen_addresses" in sql else [{"setting": "0"}]
    )
    result = await ConfigAuditor().audit(connector)
    finding = next(f for f in result.findings if f.check_name == "audit_logging")
    assert finding.status == "fail"
    assert finding.severity == "high"


@pytest.mark.asyncio
async def test_listen_addresses_star_fail():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: (
        [{"setting": "all"}] if "log_statement" in sql else [{"exists": True}] if "pgaudit" in sql else [{"setting": "*"}] if "listen_addresses" in sql else [{"setting": "30s"}]
    )
    result = await ConfigAuditor().audit(connector)
    finding = next(f for f in result.findings if f.check_name == "listen_addresses")
    assert finding.status == "fail"
    assert finding.severity == "critical"


@pytest.mark.asyncio
async def test_config_reads_native_show_columns():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: (
        [{"log_statement": "all"}]
        if "log_statement" in sql
        else [{"exists": True}]
        if "pgaudit" in sql
        else [{"listen_addresses": "*"}]
        if "listen_addresses" in sql
        else [{"statement_timeout": "30s"}]
    )
    result = await ConfigAuditor().audit(connector)
    findings = {finding.check_name: finding for finding in result.findings}
    assert findings["audit_logging"].status == "pass"
    assert findings["listen_addresses"].status == "fail"
    assert findings["statement_timeout"].status == "pass"
