import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from app.core.llm import generate_text, generate_chat


@pytest.mark.asyncio
async def test_generate_text_returns_none_on_connection_error():
    result = await generate_text("test prompt")
    assert result is None


@pytest.mark.asyncio
async def test_generate_chat_returns_none_on_connection_error():
    result = await generate_chat([{"role": "user", "content": "test"}])
    assert result is None


@pytest.mark.asyncio
async def test_generate_text_parses_response():
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {
        "choices": [{"text": "  generated text  "}]
    }

    with patch("app.core.llm.httpx.AsyncClient") as MockClient:
        instance = AsyncMock()
        instance.post.return_value = mock_response
        instance.__aenter__ = AsyncMock(return_value=instance)
        instance.__aexit__ = AsyncMock(return_value=False)
        MockClient.return_value = instance

        result = await generate_text("test")
        assert result == "generated text"


@pytest.mark.asyncio
async def test_generate_chat_parses_response():
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {
        "choices": [{"message": {"content": "  chat reply  "}}]
    }

    with patch("app.core.llm.httpx.AsyncClient") as MockClient:
        instance = AsyncMock()
        instance.post.return_value = mock_response
        instance.__aenter__ = AsyncMock(return_value=instance)
        instance.__aexit__ = AsyncMock(return_value=False)
        MockClient.return_value = instance

        result = await generate_chat([{"role": "user", "content": "hello"}])
        assert result == "chat reply"
