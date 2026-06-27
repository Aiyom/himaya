from unittest.mock import AsyncMock

import pytest

from src.auditors.cve import CVEAuditor, parse_pg_version


def test_parse_pg_version():
    result = parse_pg_version("PostgreSQL 16.3 on x86_64-linux-gnu")
    assert result["product"] == "postgresql"
    assert result["major"] == 16
    assert result["minor"] == 3


def test_parse_pg_version_with_patch():
    result = parse_pg_version("PostgreSQL 15.7.1")
    assert result["major"] == 15
    assert result["minor"] == 7


def test_controls_covered():
    assert "ECC 2-4-1" in CVEAuditor().controls_covered()


@pytest.mark.asyncio
async def test_current_version_no_cves():
    connector = AsyncMock()
    connector.execute_query.return_value = [{"version": "PostgreSQL 16.3"}]
    result = await CVEAuditor().audit(connector)
    assert result.auditor == "cve"
    assert isinstance(result.findings, list)


@pytest.mark.asyncio
async def test_version_info_in_evidence():
    connector = AsyncMock()
    connector.execute_query.return_value = [{"version": "PostgreSQL 14.2"}]
    result = await CVEAuditor().audit(connector)
    finding = next(f for f in result.findings if f.check_name == "db_version")
    assert finding.evidence["major"] == 14


@pytest.mark.asyncio
async def test_outdated_postgres_14_reports_offline_cve_catalog():
    connector = AsyncMock()
    connector.execute_query.return_value = [{"version": "PostgreSQL 14.19"}]
    result = await CVEAuditor().audit(connector)
    version = next(f for f in result.findings if f.check_name == "db_version")
    vulnerabilities = next(f for f in result.findings if f.check_name == "known_vulnerabilities")
    assert version.status == "fail"
    assert version.evidence["current_minor"] == 23
    assert "CVE-2026-2005" in vulnerabilities.evidence["cves"]
