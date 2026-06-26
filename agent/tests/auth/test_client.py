from unittest.mock import MagicMock, patch

import pytest

from src.auth.client import AuthClient


@pytest.mark.asyncio
async def test_exchange_key_for_token():
    client = AuthClient(api_url="https://api.test.himaya.sa", agent_key="hk_live_testkey")
    mock_response = MagicMock()
    mock_response.json.return_value = {"data": {"access_token": "jwt_token_here", "expires_in": 900}}
    mock_response.raise_for_status = lambda: None

    with patch("httpx.AsyncClient.post", return_value=mock_response):
        token = await client.get_token()
        assert token == "jwt_token_here"


@pytest.mark.asyncio
async def test_cached_token_reused():
    client = AuthClient(api_url="https://api.test.himaya.sa", agent_key="hk_live_testkey")
    client._token = "cached_jwt"
    client._token_expires_at = 9999999999.0

    assert await client.get_token() == "cached_jwt"


@pytest.mark.asyncio
async def test_expired_token_refreshed():
    client = AuthClient(api_url="https://api.test.himaya.sa", agent_key="hk_live_testkey")
    client._token = "old_jwt"
    client._token_expires_at = 0.0

    mock_response = MagicMock()
    mock_response.json.return_value = {"data": {"access_token": "new_jwt", "expires_in": 900}}
    mock_response.raise_for_status = lambda: None

    with patch("httpx.AsyncClient.post", return_value=mock_response):
        assert await client.get_token() == "new_jwt"


@pytest.mark.asyncio
async def test_auth_headers():
    client = AuthClient(api_url="https://api.test.himaya.sa", agent_key="hk_live_testkey")
    client._token = "my_jwt"
    client._token_expires_at = 9999999999.0

    headers = await client.auth_headers()
    assert headers["Authorization"] == "Bearer my_jwt"
