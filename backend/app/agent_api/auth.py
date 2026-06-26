import secrets
from datetime import UTC, datetime, timedelta
import jwt
from app.core.config import get_settings

def generate_agent_api_key() -> str:
    return secrets.token_hex(32)

def hash_agent_api_key(key: str) -> str:
    import hashlib
    return hashlib.sha256(key.encode()).hexdigest()

def create_agent_jwt(agent_id: str, tenant_schema: str, expires_minutes: int = 15) -> str:
    settings = get_settings()
    expire = datetime.now(UTC) + timedelta(minutes=expires_minutes)
    payload = {
        "sub": agent_id,
        "tenant": tenant_schema,
        "type": "agent",
        "exp": expire,
        "iat": datetime.now(UTC),
    }
    return jwt.encode(payload, settings.AGENT_JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)

def decode_agent_jwt(token: str) -> dict:
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.AGENT_JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except jwt.PyJWTError as e:
        raise ValueError(f"Invalid agent token: {e}") from e
    if payload.get("type") != "agent":
        raise ValueError("Invalid agent token: wrong token type")
    return payload
