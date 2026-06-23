import pytest
from httpx import ASGITransport, AsyncClient

from app.core.exceptions import (
    AuthenticationError,
    ForbiddenError,
    NotFoundError,
    ValidationError,
)
from app.core.responses import api_response


def test_api_response_success():
    result = api_response(data={"id": 1, "name": "Test"})
    assert result == {
        "data": {"id": 1, "name": "Test"},
        "error": None,
        "meta": None,
    }


def test_api_response_with_meta():
    result = api_response(data=[1, 2, 3], meta={"total": 100, "page": 1})
    assert result["data"] == [1, 2, 3]
    assert result["meta"] == {"total": 100, "page": 1}


@pytest.mark.asyncio
async def test_authentication_error_returns_401():
    from fastapi import FastAPI
    from app.core.exceptions import register_exception_handlers

    test_app = FastAPI()
    register_exception_handlers(test_app)

    @test_app.get("/test")
    async def fail():
        raise AuthenticationError()

    async with AsyncClient(
        transport=ASGITransport(app=test_app), base_url="http://test"
    ) as ac:
        resp = await ac.get("/test")

    assert resp.status_code == 401
    body = resp.json()
    assert body["data"] is None
    assert body["error"]["code"] == "AUTHENTICATION_ERROR"
    assert "stack" not in resp.text.lower()
    assert "traceback" not in resp.text.lower()


@pytest.mark.asyncio
async def test_unhandled_error_returns_500_no_stacktrace():
    from fastapi import FastAPI
    from app.core.exceptions import register_exception_handlers

    test_app = FastAPI()
    register_exception_handlers(test_app)

    @test_app.get("/test")
    async def fail():
        raise RuntimeError("internal database connection pool exhausted")

    async with AsyncClient(
        transport=ASGITransport(app=test_app, raise_app_exceptions=False), base_url="http://test"
    ) as ac:
        resp = await ac.get("/test")

    assert resp.status_code == 500
    body = resp.json()
    assert body["error"]["code"] == "INTERNAL_ERROR"
    assert "database" not in body["error"]["message"].lower()
    assert "pool" not in body["error"]["message"].lower()
