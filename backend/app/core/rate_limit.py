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


async def rate_limit_login(request: Request) -> None:
    """5 requests per 15 minutes per IP for login endpoints."""
    try:
        redis = get_redis()
        ip = request.client.host if request.client else "unknown"
        key = f"rl:login:{ip}"
        await _check_rate(redis, key, max_requests=5, window_seconds=900)
    except RateLimitError:
        raise
    except Exception:
        logger.warning("rate_limiter_unavailable", endpoint="login")


async def rate_limit_api(request: Request) -> None:
    """100 requests per minute per IP for general API endpoints."""
    try:
        redis = get_redis()
        ip = request.client.host if request.client else "unknown"
        key = f"rl:api:{ip}"
        await _check_rate(redis, key, max_requests=100, window_seconds=60)
    except RateLimitError:
        raise
    except Exception:
        logger.warning("rate_limiter_unavailable", endpoint="api")
