from __future__ import annotations

from abc import ABC, abstractmethod

from src.models import TableInfo


class BaseConnector(ABC):
    @abstractmethod
    async def connect(self) -> None: ...

    @abstractmethod
    async def list_tables(self) -> list[TableInfo]: ...

    @abstractmethod
    async def count_pattern(self, table: str, column: str, regex: str) -> int: ...

    @abstractmethod
    async def sample_rows(self, table: str, column: str, limit: int = 100) -> list[str]: ...

    @abstractmethod
    async def execute_query(self, sql: str, params: dict | None = None) -> list[dict]: ...

    @abstractmethod
    async def close(self) -> None: ...
