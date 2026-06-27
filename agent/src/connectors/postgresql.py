from __future__ import annotations

import re

import asyncpg
import structlog

from src.connectors.base import BaseConnector
from src.models import TableInfo

logger = structlog.get_logger()

LIST_TABLES_SQL = """
    SELECT
        t.table_schema,
        t.table_name,
        COALESCE(s.n_live_tup, 0) AS row_count,
        array_agg(c.column_name ORDER BY c.ordinal_position) AS columns
    FROM information_schema.tables t
    JOIN information_schema.columns c
        ON c.table_schema = t.table_schema AND c.table_name = t.table_name
    LEFT JOIN pg_stat_user_tables s
        ON s.schemaname = t.table_schema AND s.relname = t.table_name
    WHERE t.table_schema NOT IN ('pg_catalog', 'information_schema')
      AND t.table_type = 'BASE TABLE'
    GROUP BY t.table_schema, t.table_name, s.n_live_tup
    ORDER BY t.table_schema, t.table_name;
"""

IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def quote_identifier(identifier: str) -> str:
    if not IDENTIFIER_RE.match(identifier):
        raise ValueError(f"Invalid SQL identifier: {identifier}")
    return f'"{identifier}"'


class PostgreSQLConnector(BaseConnector):
    def __init__(
        self,
        host: str,
        port: int,
        db: str,
        user: str,
        password: str,
        ssl: str = "prefer",
    ):
        self._host = host
        self._port = port
        self._db = db
        self._user = user
        self._password = password
        self._ssl = ssl
        self._pool: asyncpg.Pool | None = None

    async def connect(self) -> None:
        self._pool = await asyncpg.create_pool(
            host=self._host,
            port=self._port,
            database=self._db,
            user=self._user,
            password=self._password,
            ssl=self._ssl,
            min_size=1,
            max_size=3,
        )
        logger.info("postgresql_connected", host=self._host, db=self._db)

    def _require_pool(self) -> asyncpg.Pool:
        if self._pool is None:
            raise RuntimeError("PostgreSQLConnector is not connected")
        return self._pool

    async def list_tables(self) -> list[TableInfo]:
        async with self._require_pool().acquire() as conn:
            rows = await conn.fetch(LIST_TABLES_SQL)
            tables = []
            for row in rows:
                row_count = row["row_count"]
                if row_count == 0:
                    schema_name = quote_identifier(row["table_schema"])
                    table_name = quote_identifier(row["table_name"])
                    row_count = await conn.fetchval(
                        f"SELECT COUNT(*) FROM {schema_name}.{table_name}"
                    )
                tables.append(
                    TableInfo(
                        schema_name=row["table_schema"],
                        table_name=row["table_name"],
                        row_count=row_count,
                        columns=row["columns"],
                    )
                )
            return tables

    async def count_pattern(self, table: str, column: str, regex: str) -> int:
        table_name = quote_identifier(table)
        column_name = quote_identifier(column)
        sql = f"SELECT COUNT(*) FROM {table_name} WHERE {column_name}::text ~ $1"
        postgres_regex = regex.replace(r"\b", r"\y").replace(r"\d", "[0-9]")
        async with self._require_pool().acquire() as conn:
            return await conn.fetchval(sql, postgres_regex)

    async def sample_rows(self, table: str, column: str, limit: int = 100) -> list[str]:
        table_name = quote_identifier(table)
        column_name = quote_identifier(column)
        sql = f"SELECT {column_name}::text FROM {table_name} WHERE {column_name} IS NOT NULL LIMIT $1"
        async with self._require_pool().acquire() as conn:
            rows = await conn.fetch(sql, limit)
            return [str(row[0]) for row in rows if row[0] is not None]

    async def execute_query(self, sql: str, params: dict | None = None) -> list[dict]:
        async with self._require_pool().acquire() as conn:
            rows = await conn.fetch(sql, *(params or {}).values())
            return [dict(row) for row in rows]

    async def close(self) -> None:
        if self._pool:
            await self._pool.close()
            logger.info("postgresql_disconnected")
