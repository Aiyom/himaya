from unittest.mock import AsyncMock

import pytest

from src.monitors.export_file_monitor import ExportFileMonitor


@pytest.mark.asyncio
async def test_export_file_monitor_reports_export_files_only(tmp_path):
    (tmp_path / "customers.csv").write_text("email\nuser@example.com\n")
    (tmp_path / "notes.txt").write_text("not an export")
    nested = tmp_path / "backups"
    nested.mkdir()
    (nested / "nightly.dump").write_text("metadata")

    events = await ExportFileMonitor([str(tmp_path)]).collect(AsyncMock())

    paths = {event["path"] for event in events}
    assert str(tmp_path / "customers.csv") in paths
    assert str(nested / "nightly.dump") in paths
    assert str(tmp_path / "notes.txt") not in paths
