from unittest.mock import AsyncMock

import pytest

from src.auditors.access import AccessAuditor


def test_controls_covered():
    controls = AccessAuditor().controls_covered()
    assert "ECC 2-2-1" in controls
    assert "ECC 2-2-3" in controls


@pytest.mark.asyncio
async def test_no_extra_superusers_pass():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: [] if "rolsuper" in sql else [{"setting": "on"}]
    result = await AccessAuditor().audit(connector)
    finding = next(f for f in result.findings if f.check_name == "superuser_accounts")
    assert finding.status == "pass"


@pytest.mark.asyncio
async def test_extra_superusers_fail():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: [{"rolname": "dev_admin"}] if "rolsuper" in sql else []
    result = await AccessAuditor().audit(connector)
    finding = next(f for f in result.findings if f.check_name == "superuser_accounts")
    assert finding.status == "fail"
    assert finding.severity == "high"


@pytest.mark.asyncio
async def test_password_encryption_scram():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: [{"setting": "scram-sha-256"}] if "password_encryption" in sql else []
    result = await AccessAuditor().audit(connector)
    finding = next(f for f in result.findings if f.check_name == "password_encryption")
    assert finding.status == "pass"


@pytest.mark.asyncio
async def test_password_encryption_md5_fail():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: [{"setting": "md5"}] if "password_encryption" in sql else []
    result = await AccessAuditor().audit(connector)
    finding = next(f for f in result.findings if f.check_name == "password_encryption")
    assert finding.status == "fail"
    assert finding.severity == "high"


@pytest.mark.asyncio
async def test_password_encryption_reads_native_show_column():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: (
        [{"password_encryption": "scram-sha-256"}]
        if "password_encryption" in sql
        else []
    )
    result = await AccessAuditor().audit(connector)
    finding = next(f for f in result.findings if f.check_name == "password_encryption")
    assert finding.status == "pass"
