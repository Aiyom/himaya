import pytest
from httpx import ASGITransport, AsyncClient

from app.core.middleware import SecurityHeadersMiddleware


@pytest.mark.asyncio
async def test_security_headers_present():
    from fastapi import FastAPI

    test_app = FastAPI()
    test_app.add_middleware(SecurityHeadersMiddleware)

    @test_app.get("/test")
    async def ok():
        return {"ok": True}

    async with AsyncClient(
        transport=ASGITransport(app=test_app), base_url="http://test"
    ) as ac:
        resp = await ac.get("/test")

    assert resp.headers["X-Content-Type-Options"] == "nosniff"
    assert resp.headers["X-Frame-Options"] == "DENY"
    assert resp.headers["X-XSS-Protection"] == "1; mode=block"
    assert "Content-Security-Policy" in resp.headers
    assert resp.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert "max-age=" in resp.headers["Strict-Transport-Security"]


@pytest.mark.asyncio
async def test_security_headers_no_server_header():
    from fastapi import FastAPI

    test_app = FastAPI()
    test_app.add_middleware(SecurityHeadersMiddleware)

    @test_app.get("/test")
    async def ok():
        return {"ok": True}

    async with AsyncClient(
        transport=ASGITransport(app=test_app), base_url="http://test"
    ) as ac:
        resp = await ac.get("/test")

    assert "server" not in {k.lower() for k in resp.headers.keys()}
