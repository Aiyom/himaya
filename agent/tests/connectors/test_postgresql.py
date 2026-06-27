import pytest
from unittest.mock import AsyncMock, MagicMock

from src.connectors.base import BaseConnector
from src.connectors.postgresql import PostgreSQLConnector, quote_identifier


def test_postgresql_is_base_connector():
    assert issubclass(PostgreSQLConnector, BaseConnector)


def test_quote_identifier_rejects_unsafe_identifier():
    with pytest.raises(ValueError):
        quote_identifier('customers"; DROP TABLE users; --')


@pytest.mark.asyncio
async def test_list_tables():
    connector = PostgreSQLConnector(
        host="localhost",
        port=5432,
        db="test",
        user="reader",
        password="secret",
        ssl="prefer",
    )
    mock_pool = MagicMock()
    mock_conn = AsyncMock()
    mock_pool.acquire.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_pool.acquire.return_value.__aexit__ = AsyncMock(return_value=False)
    mock_conn.fetch.return_value = [
        {
            "table_schema": "public",
            "table_name": "customers",
            "row_count": 12400,
            "columns": ["id", "phone", "email", "name"],
        },
    ]
    connector._pool = mock_pool

    tables = await connector.list_tables()
    assert len(tables) == 1
    assert tables[0].table_name == "customers"
    assert tables[0].row_count == 12400


@pytest.mark.asyncio
async def test_list_tables_counts_rows_when_statistics_are_empty():
    connector = PostgreSQLConnector(
        host="localhost",
        port=5432,
        db="test",
        user="reader",
        password="secret",
        ssl="prefer",
    )
    mock_pool = MagicMock()
    mock_conn = AsyncMock()
    mock_pool.acquire.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_pool.acquire.return_value.__aexit__ = AsyncMock(return_value=False)
    mock_conn.fetch.return_value = [
        {
            "table_schema": "public",
            "table_name": "customers",
            "row_count": 0,
            "columns": ["id"],
        },
    ]
    mock_conn.fetchval.return_value = 12
    connector._pool = mock_pool

    tables = await connector.list_tables()

    assert tables[0].row_count == 12
    mock_conn.fetchval.assert_awaited_once_with('SELECT COUNT(*) FROM "public"."customers"')


@pytest.mark.asyncio
async def test_count_pattern():
    connector = PostgreSQLConnector(
        host="localhost",
        port=5432,
        db="test",
        user="reader",
        password="secret",
        ssl="prefer",
    )
    mock_pool = MagicMock()
    mock_conn = AsyncMock()
    mock_pool.acquire.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_pool.acquire.return_value.__aexit__ = AsyncMock(return_value=False)
    mock_conn.fetchval.return_value = 847

    connector._pool = mock_pool

    count = await connector.count_pattern("customers", "phone", r"\+966\d{9}")
    assert count == 847
    assert mock_conn.fetchval.await_args.args[1] == r"\+966[0-9]{9}"


@pytest.mark.asyncio
async def test_sample_rows():
    connector = PostgreSQLConnector(
        host="localhost",
        port=5432,
        db="test",
        user="reader",
        password="secret",
        ssl="prefer",
    )
    mock_pool = MagicMock()
    mock_conn = AsyncMock()
    mock_pool.acquire.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_pool.acquire.return_value.__aexit__ = AsyncMock(return_value=False)
    mock_conn.fetch.return_value = [
        {0: "+966501234567"},
        {0: "+966559876543"},
        {0: "not a phone"},
    ]
    connector._pool = mock_pool

    rows = await connector.sample_rows("customers", "phone", limit=100)
    assert len(rows) == 3
    assert rows[0] == "+966501234567"


@pytest.mark.asyncio
async def test_execute_query():
    connector = PostgreSQLConnector(
        host="localhost",
        port=5432,
        db="test",
        user="reader",
        password="secret",
        ssl="prefer",
    )
    mock_pool = MagicMock()
    mock_conn = AsyncMock()
    mock_pool.acquire.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_pool.acquire.return_value.__aexit__ = AsyncMock(return_value=False)
    mock_conn.fetch.return_value = [
        {"version": "PostgreSQL 16.3"},
    ]
    connector._pool = mock_pool

    result = await connector.execute_query("SELECT version()")
    assert result[0]["version"] == "PostgreSQL 16.3"
