import json

import pytest

from src.connectors.base import BaseConnector
from src.connectors.filesystem import FilesystemConnector


def test_filesystem_is_base_connector():
    assert issubclass(FilesystemConnector, BaseConnector)


@pytest.mark.asyncio
async def test_scan_csv(tmp_path):
    csv_file = tmp_path / "data.csv"
    csv_file.write_text("name,phone,email\nAhmed,+966501234567,a@b.com\nSarah,0512345678,s@d.com\n")

    connector = FilesystemConnector(paths=[str(tmp_path)])
    await connector.connect()
    tables = await connector.list_tables()
    assert len(tables) == 1
    assert tables[0].table_name == "data.csv"

    samples = await connector.sample_rows("data.csv", "phone", limit=10)
    assert "+966501234567" in samples


@pytest.mark.asyncio
async def test_scan_json(tmp_path):
    json_file = tmp_path / "users.json"
    json_file.write_text(json.dumps([{"name": "Ahmed", "phone": "+966501234567"}, {"name": "Sarah", "phone": "0512345678"}]))

    connector = FilesystemConnector(paths=[str(tmp_path)])
    await connector.connect()
    tables = await connector.list_tables()
    assert any(t.table_name == "users.json" for t in tables)
