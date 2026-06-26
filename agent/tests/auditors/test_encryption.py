from unittest.mock import AsyncMock

import pytest

from src.auditors.base import BaseAuditor
from src.auditors.encryption import EncryptionAuditor


def test_encryption_auditor_is_base_auditor():
    assert issubclass(EncryptionAuditor, BaseAuditor)


def test_controls_covered():
    controls = EncryptionAuditor().controls_covered()
    assert "ECC 2-3-1" in controls
    assert "ECC 2-3-2" in controls
    assert "PDPL art-14" in controls


@pytest.mark.asyncio
async def test_ssl_enabled_pass():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: [{"setting": "on"}] if "ssl" in sql.lower() else []
    result = await EncryptionAuditor().audit(connector)
    finding = next(f for f in result.findings if f.check_name == "ssl_enabled")
    assert finding.status == "pass"


@pytest.mark.asyncio
async def test_ssl_disabled_fail():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: [{"setting": "off"}] if "ssl" in sql.lower() else []
    result = await EncryptionAuditor().audit(connector)
    finding = next(f for f in result.findings if f.check_name == "ssl_enabled")
    assert finding.status == "fail"
    assert finding.severity == "critical"


@pytest.mark.asyncio
async def test_pgcrypto_available():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: [{"exists": True}] if "pgcrypto" in sql else [{"setting": "on"}]
    result = await EncryptionAuditor().audit(connector)
    finding = next(f for f in result.findings if f.check_name == "pgcrypto_available")
    assert finding.status == "pass"
