from unittest.mock import AsyncMock

from src.scheduler.daemon import AgentDaemon


def test_daemon_creation():
    daemon = AgentDaemon("0 2 * * *", 60, AsyncMock(), AsyncMock())
    assert daemon._scan_schedule == "0 2 * * *"
    assert daemon._monitor_interval == 60


def test_parse_cron():
    daemon = AgentDaemon("0 2 * * *", 60, AsyncMock(), AsyncMock())
    parts = daemon._parse_cron("0 2 * * *")
    assert parts["minute"] == "0"
    assert parts["hour"] == "2"


def test_parse_cron_daily():
    daemon = AgentDaemon("30 3 * * *", 60, AsyncMock(), AsyncMock())
    parts = daemon._parse_cron("30 3 * * *")
    assert parts["minute"] == "30"
    assert parts["hour"] == "3"
