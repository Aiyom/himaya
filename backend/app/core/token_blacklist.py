import structlog
from app.core.redis import get_redis

logger = structlog.get_logger()

BLACKLIST_PREFIX = "token_blacklist:"


async def blacklist_token(jti: str, ttl_seconds: int) -> None:
    redis = get_redis()
    await redis.setex(f"{BLACKLIST_PREFIX}{jti}", ttl_seconds, "1")


async def is_token_blacklisted(jti: str) -> bool:
    try:
        redis = get_redis()
        return await redis.exists(f"{BLACKLIST_PREFIX}{jti}") > 0
    except Exception:
        logger.warning("token_blacklist_check_failed", jti=jti)
        return False
