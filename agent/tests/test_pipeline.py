from unittest.mock import AsyncMock, MagicMock

import pytest

from src.models import PIIMatch, TableInfo
from src.pipeline import DiscoveryPipeline


@pytest.fixture
def mock_connector():
    conn = AsyncMock()
    conn.list_tables.return_value = [
        TableInfo(
            schema_name="public",
            table_name="customers",
            row_count=12400,
            columns=["id", "phone", "national_id", "created_at"],
        ),
    ]
    conn.count_pattern.return_value = 11000
    conn.sample_rows.return_value = ["+966501234567", "+966559876543", "not a phone"]
    conn.execute_query.return_value = [{"version": "PostgreSQL 16.3"}]
    return conn


@pytest.fixture
def mock_regex_detector():
    detector = MagicMock()
    detector.detect.return_value = [
        PIIMatch(pii_type="phone_sa", detector="regex", confidence=0.7),
    ]
    detector.supported_types.return_value = ["phone_sa"]
    return detector


@pytest.mark.asyncio
async def test_pipeline_produces_report(mock_connector, mock_regex_detector):
    pipeline = DiscoveryPipeline(
        connector=mock_connector,
        detectors=[mock_regex_detector],
        agent_id="agent-001",
        agent_key="hk_live_test",
    )
    report = await pipeline.run()
    assert report.agent_id == "agent-001"
    assert report.database_type == "postgresql"
    assert len(report.tables) == 1
    assert report.signature != ""


@pytest.mark.asyncio
async def test_pipeline_calls_count_pattern(mock_connector, mock_regex_detector):
    pipeline = DiscoveryPipeline(
        connector=mock_connector,
        detectors=[mock_regex_detector],
        agent_id="agent-001",
        agent_key="hk_live_test",
    )
    await pipeline.run()
    assert mock_connector.count_pattern.called


@pytest.mark.asyncio
async def test_pipeline_report_is_signed(mock_connector, mock_regex_detector):
    pipeline = DiscoveryPipeline(
        connector=mock_connector,
        detectors=[mock_regex_detector],
        agent_id="agent-001",
        agent_key="hk_live_test",
    )
    report = await pipeline.run()
    assert len(report.signature) == 64


@pytest.mark.asyncio
async def test_pipeline_does_not_treat_generic_timestamp_as_birth_date():
    connector = AsyncMock()
    connector.list_tables.return_value = [
        TableInfo(
            schema_name="public",
            table_name="events",
            row_count=1,
            columns=["created_at"],
        )
    ]
    connector.sample_rows.return_value = ["2026-06-27T12:00:00"]
    connector.execute_query.return_value = [{"version": "PostgreSQL 16.3"}]
    detector = MagicMock()
    detector.detect.return_value = [
        PIIMatch(pii_type="date_of_birth", detector="regex", confidence=0.7)
    ]

    report = await DiscoveryPipeline(
        connector=connector,
        detectors=[detector],
        agent_id="agent-001",
        agent_key="hk_live_test",
    ).run()

    assert report.summary.pii_columns_found == 0
    connector.count_pattern.assert_not_awaited()
