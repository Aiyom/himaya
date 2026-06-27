from unittest.mock import AsyncMock

import pytest

from src.auditors.backup import BackupAuditor


def test_controls_covered():
    assert "ECC 2-8-1" in BackupAuditor().controls_covered()


@pytest.mark.asyncio
async def test_wal_archiving_enabled():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: [{"setting": "on"}] if "archive_mode" in sql else []
    result = await BackupAuditor().audit(connector)
    finding = next(f for f in result.findings if f.check_name == "wal_archiving")
    assert finding.status == "pass"


@pytest.mark.asyncio
async def test_wal_archiving_disabled():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: [{"setting": "off"}] if "archive_mode" in sql else []
    result = await BackupAuditor().audit(connector)
    finding = next(f for f in result.findings if f.check_name == "wal_archiving")
    assert finding.status == "fail"


@pytest.mark.asyncio
async def test_restore_test_is_explicitly_manual():
    connector = AsyncMock()
    connector.execute_query.return_value = []
    result = await BackupAuditor().audit(connector)
    finding = next(f for f in result.findings if f.check_name == "backup_restore_test")
    assert finding.status == "manual"
    assert finding.evidence["automatable_from_read_only_connection"] is False
