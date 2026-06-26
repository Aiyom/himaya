from __future__ import annotations

import structlog

try:
    import aiomysql
except ImportError:
    aiomysql = None

from src.connectors.base import BaseConnector
from src.models import TableInfo

logger = structlog.get_logger()


class MySQLConnector(BaseConnector):
    def __init__(self, host: str, port: int, db: str, user: str, password: str):
        self._host = host
        self._port = port
        self._db = db
        self._user = user
        self._password = password
        self._pool = None

    async def connect(self) -> None:
        if aiomysql is None:
            raise RuntimeError("aiomysql is not installed")
        self._pool = await aiomysql.create_pool(
            host=self._host,
            port=self._port,
            db=self._db,
            user=self._user,
            password=self._password,
            minsize=1,
            maxsize=3,
        )
        logger.info("mysql_connected", host=self._host, db=self._db)

    async def list_tables(self) -> list[TableInfo]:
        if self._pool is None or aiomysql is None:
            raise RuntimeError("MySQLConnector is not connected")
        async with self._pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    "SELECT table_name, table_rows FROM information_schema.tables "
                    "WHERE table_schema = %s AND table_type = 'BASE TABLE'",
                    (self._db,),
                )
                rows = await cur.fetchall()
                tables = []
                for row in rows:
                    await cur.execute(
                        "SELECT column_name FROM information_schema.columns "
                        "WHERE table_schema = %s AND table_name = %s",
                        (self._db, row["table_name"]),
                    )
                    cols = await cur.fetchall()
                    tables.append(
                        TableInfo(
                            schema_name=self._db,
                            table_name=row["table_name"],
                            row_count=row.get("table_rows", 0) or 0,
                            columns=[c["column_name"] for c in cols],
                        )
                    )
                return tables

    def _build_count_sql(self, table: str, column: str, regex: str) -> str:
        return f"SELECT COUNT(*) AS cnt FROM `{table}` WHERE `{column}` REGEXP '{regex}'"

    async def count_pattern(self, table: str, column: str, regex: str) -> int:
        if self._pool is None or aiomysql is None:
            raise RuntimeError("MySQLConnector is not connected")
        async with self._pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(self._build_count_sql(table, column, regex))
                row = await cur.fetchone()
                return row["cnt"] if row else 0

    async def sample_rows(self, table: str, column: str, limit: int = 100) -> list[str]:
        if self._pool is None:
            raise RuntimeError("MySQLConnector is not connected")
        async with self._pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(f"SELECT `{column}` FROM `{table}` LIMIT %s", (limit,))
                rows = await cur.fetchall()
                return [str(r[0]) for r in rows if r[0] is not None]

    async def execute_query(self, sql: str, params: dict | None = None) -> list[dict]:
        if self._pool is None or aiomysql is None:
            raise RuntimeError("MySQLConnector is not connected")
        async with self._pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(sql)
                return await cur.fetchall()

    async def close(self) -> None:
        if self._pool:
            self._pool.close()
            await self._pool.wait_closed()
