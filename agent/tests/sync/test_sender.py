from unittest.mock import AsyncMock, patch

import pytest

from src.sync.offline_cache import OfflineCache
from src.sync.sender import Sender


@pytest.mark.asyncio
async def test_send_report_success():
    auth = AsyncMock()
    auth.auth_headers.return_value = {"Authorization": "Bearer jwt"}

    mock_response = AsyncMock()
    mock_response.raise_for_status = lambda: None

    sender = Sender(api_url="https://api.test.himaya.sa", auth_client=auth)

    with patch("httpx.AsyncClient.post", return_value=mock_response):
        result = await sender.send_scan_report('{"agent_id": "a1"}', "sig123")
        assert result is True


@pytest.mark.asyncio
async def test_send_report_failure_returns_false():
    auth = AsyncMock()
    auth.auth_headers.return_value = {"Authorization": "Bearer jwt"}

    sender = Sender(api_url="https://api.test.himaya.sa", auth_client=auth)

    with patch("httpx.AsyncClient.post", side_effect=Exception("network error")):
        result = await sender.send_scan_report('{"agent_id": "a1"}', "sig123")
        assert result is False


@pytest.mark.asyncio
async def test_is_connected():
    sender = Sender(api_url="https://api.test.himaya.sa", auth_client=AsyncMock())
    sender._last_success = True
    assert sender.is_connected is True


@pytest.mark.asyncio
async def test_failed_report_is_encrypted_and_flushed_when_online(tmp_path):
    auth = AsyncMock()
    auth.auth_headers.return_value = {"Authorization": "Bearer jwt"}
    cache = OfflineCache(str(tmp_path / "sender-cache.db"), "agent-key")
    sender = Sender("https://api.test.himaya.sa", auth, cache)

    with patch("httpx.AsyncClient.post", side_effect=Exception("offline")):
        assert await sender.send_scan_report('{"agent_id":"a1"}', "sig") is True
    assert cache.count() == 1

    response = AsyncMock()
    response.raise_for_status = lambda: None
    with patch("httpx.AsyncClient.post", return_value=response) as post:
        assert await sender.send_heartbeat('{"ok":true}', "sig2") is True
    assert post.call_count == 2
    assert cache.count() == 0
