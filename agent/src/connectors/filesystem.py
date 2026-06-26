from __future__ import annotations

import csv
import json
import os
import re

import structlog

from src.connectors.base import BaseConnector
from src.models import TableInfo

logger = structlog.get_logger()
SUPPORTED_EXTENSIONS = {".csv", ".json", ".xlsx"}


class FilesystemConnector(BaseConnector):
    def __init__(self, paths: list[str]):
        self._paths = paths
        self._files: dict[str, dict] = {}

    async def connect(self) -> None:
        for path in self._paths:
            if os.path.isdir(path):
                for fname in os.listdir(path):
                    self._register_file(os.path.join(path, fname))
            elif os.path.isfile(path):
                self._register_file(path)
        logger.info("filesystem_connected", files=len(self._files))

    def _register_file(self, path: str) -> None:
        fname = os.path.basename(path)
        ext = os.path.splitext(fname)[1].lower()
        if ext in SUPPORTED_EXTENSIONS:
            self._files[fname] = {"path": path, "ext": ext}

    async def list_tables(self) -> list[TableInfo]:
        tables = []
        for fname, info in self._files.items():
            columns, row_count = self._read_schema(info["path"], info["ext"])
            tables.append(TableInfo("file", fname, row_count, columns))
        return tables

    def _read_schema(self, path: str, ext: str) -> tuple[list[str], int]:
        if ext == ".csv":
            with open(path, newline="", encoding="utf-8") as f:
                reader = csv.reader(f)
                headers = next(reader, [])
                return headers, sum(1 for _ in reader)
        if ext == ".json":
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list) and data:
                    return list(data[0].keys()), len(data)
        return [], 0

    async def count_pattern(self, table: str, column: str, regex: str) -> int:
        samples = await self.sample_rows(table, column, limit=10000)
        pattern = re.compile(regex)
        return sum(1 for value in samples if pattern.search(value))

    async def sample_rows(self, table: str, column: str, limit: int = 100) -> list[str]:
        info = self._files.get(table)
        if not info:
            return []
        if info["ext"] == ".csv":
            values = []
            with open(info["path"], newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for i, row in enumerate(reader):
                    if i >= limit:
                        break
                    if row.get(column) is not None:
                        values.append(str(row[column]))
            return values
        if info["ext"] == ".json":
            with open(info["path"], encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                return [str(item[column]) for item in data[:limit] if column in item and item[column] is not None]
        return []

    async def execute_query(self, sql: str, params: dict | None = None) -> list[dict]:
        return []

    async def close(self) -> None:
        self._files.clear()
