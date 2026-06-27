import pytest
from unittest.mock import AsyncMock, patch

from fastapi import Depends, FastAPI
from httpx import ASGITransport, AsyncClient

from app.core.exceptions import RateLimitError
from app.core.rate_limit import _check_rate, rate_limit_login, rate_limit_api


class FakeRedis:
    """In-memory fake that mimics redis sorted-set rate limiting."""

    def __init__(self):
        self._store: dict[str, list[float]] = {}

    def pipeline(self):
        return FakePipeline(self)


class FakePipeline:
    def __init__(self, redis: FakeRedis):
        self._redis = redis
        self._ops: list[tuple] = []

    def zremrangebyscore(self, key, min_score, max_score):
        self._ops.append(("zremrangebyscore", key, min_score, max_score))
        return self

    def zadd(self, key, mapping):
        self._ops.append(("zadd", key, mapping))
        return self

    def zcard(self, key):
        self._ops.append(("zcard", key))
        return self

    def expire(self, key, seconds):
        self._ops.append(("expire", key, seconds))
        return self

    async def execute(self):
        results = []
        for op in self._ops:
            name = op[0]
            key = op[1]
            bucket = self._redis._store.setdefault(key, [])
            if name == "zremrangebyscore":
                max_score = op[3]
                self._redis._store[key] = [s for s in bucket if s > max_score]
                results.append(None)
            elif name == "zadd":
                mapping = op[2]
                for score in mapping.values():
                    self._redis._store[key].append(score)
                results.append(None)
            elif name == "zcard":
                results.append(len(self._redis._store.get(key, [])))
            elif name == "expire":
                results.append(None)
        return results


@pytest.mark.asyncio
async def test_check_rate_allows_within_limit():
    redis = FakeRedis()
    for _ in range(5):
        await _check_rate(redis, "test:key", max_requests=5, window_seconds=60)


@pytest.mark.asyncio
async def test_check_rate_blocks_over_limit():
    redis = FakeRedis()
    for _ in range(5):
        await _check_rate(redis, "test:key", max_requests=5, window_seconds=60)
    with pytest.raises(RateLimitError):
        await _check_rate(redis, "test:key", max_requests=5, window_seconds=60)


@pytest.mark.asyncio
async def test_rate_limit_login_returns_429():
    fake = FakeRedis()
    with patch("app.core.rate_limit.get_redis", return_value=fake):
        test_app = FastAPI()

        @test_app.post("/login", dependencies=[Depends(rate_limit_login)])
        async def login():
            return {"ok": True}

        from app.core.exceptions import register_exception_handlers
        register_exception_handlers(test_app)

        async with AsyncClient(transport=ASGITransport(app=test_app), base_url="http://test") as ac:
            for _ in range(5):
                resp = await ac.post("/login")
                assert resp.status_code == 200
            resp = await ac.post("/login")
            assert resp.status_code == 429
            assert resp.json()["error"]["code"] == "RATE_LIMIT_EXCEEDED"


@pytest.mark.asyncio
async def test_rate_limit_api_allows_100_per_minute():
    fake = FakeRedis()
    with patch("app.core.rate_limit.get_redis", return_value=fake):
        test_app = FastAPI()

        @test_app.get("/data", dependencies=[Depends(rate_limit_api)])
        async def data():
            return {"ok": True}

        from app.core.exceptions import register_exception_handlers
        register_exception_handlers(test_app)

        async with AsyncClient(transport=ASGITransport(app=test_app), base_url="http://test") as ac:
            for _ in range(100):
                resp = await ac.get("/data")
                assert resp.status_code == 200
            resp = await ac.get("/data")
            assert resp.status_code == 429


@pytest.mark.asyncio
async def test_separate_keys_dont_interfere():
    redis = FakeRedis()
    for _ in range(5):
        await _check_rate(redis, "rl:login:1.2.3.4", max_requests=5, window_seconds=60)
    await _check_rate(redis, "rl:login:5.6.7.8", max_requests=5, window_seconds=60)
