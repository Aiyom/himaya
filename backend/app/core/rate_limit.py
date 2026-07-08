import time

import structlog
from fastapi import Request
from redis.asyncio import Redis

from app.core.exceptions import RateLimitError
from app.core.redis import get_redis

logger = structlog.get_logger()


async def _check_rate(redis: Redis, key: str, max_requests: int, window_seconds: int) -> None:
    now = time.time()
    window_start = now - window_seconds
    pipe = redis.pipeline()
    pipe.zremrangebyscore(key, 0, window_start)
    pipe.zadd(key, {str(now): now})
    pipe.zcard(key)
    pipe.expire(key, window_seconds)
    results = await pipe.execute()
    count = results[2]
    if count > max_requests:
        raise RateLimitError()


async def _rate_limit(request: Request, prefix: str, max_requests: int, window_seconds: int, fail_closed: bool = True) -> None:
    try:
        redis = get_redis()
        ip = request.client.host if request.client else "unknown"
        key = f"rl:{prefix}:{ip}"
        await _check_rate(redis, key, max_requests=max_requests, window_seconds=window_seconds)
    except RateLimitError:
        raise
    except Exception:
        logger.warning("rate_limiter_unavailable", endpoint=prefix)
        if fail_closed:
            raise RateLimitError("Rate limiter unavailable — please try again later")


async def rate_limit_login(request: Request) -> None:
    """5 requests per 15 minutes per IP for login endpoints."""
    await _rate_limit(request, "login", max_requests=5, window_seconds=900)


async def rate_limit_mfa(request: Request) -> None:
    """5 attempts per 15 minutes per IP for MFA verification."""
    await _rate_limit(request, "mfa", max_requests=5, window_seconds=900)


async def rate_limit_api(request: Request) -> None:
    """100 requests per minute per IP for general API endpoints."""
    await _rate_limit(request, "api", max_requests=100, window_seconds=60, fail_closed=False)


async def rate_limit_agent(request: Request) -> None:
    """High-throughput ingestion limit for on-premise agents flushing scan batches."""
    await _rate_limit(request, "agent", max_requests=5000, window_seconds=60, fail_closed=False)
