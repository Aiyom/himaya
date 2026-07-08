import secrets
from datetime import UTC, datetime, timedelta
import uuid
import pyotp
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.exceptions import AuthenticationError, ValidationError
from app.core.redis import get_redis
from app.core.security import create_access_token, create_refresh_token, hash_password, verify_password
from app.modules.auth.models import User
from app.modules.auth.schemas import UserRegisterRequest

MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_MINUTES = 15

def validate_password_strength(password: str) -> str:
    if len(password) < 12:
        raise ValueError("Password must be at least 12 characters")
    return password

async def register_user(session: AsyncSession, request: UserRegisterRequest, tenant_id: uuid.UUID) -> User:
    validate_password_strength(request.password)
    existing = await session.execute(select(User).where(User.email == request.email.lower()))
    if existing.scalar_one_or_none():
        raise ValidationError("Email already registered")
    user = User(
        email=request.email.lower(),
        password_hash=hash_password(request.password),
        full_name=request.full_name,
        tenant_id=tenant_id,
    )
    session.add(user)
    await session.flush()
    return user

async def authenticate_user(session: AsyncSession, email: str, password: str) -> User:
    result = await session.execute(select(User).where(User.email == email.lower(), User.is_active.is_(True)))
    user = result.scalar_one_or_none()
    if not user:
        hash_password("dummy-to-prevent-timing-attack")
        raise AuthenticationError("Invalid email or password")
    if user.locked_until and user.locked_until > datetime.now(UTC):
        raise AuthenticationError("Account temporarily locked. Try again later")
    if not verify_password(password, user.password_hash):
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= MAX_LOGIN_ATTEMPTS:
            user.locked_until = datetime.now(UTC) + timedelta(minutes=LOCKOUT_MINUTES)
        await session.flush()
        raise AuthenticationError("Invalid email or password")
    user.failed_login_attempts = 0
    user.locked_until = None
    await session.flush()
    return user

def generate_mfa_secret() -> str:
    return pyotp.random_base32()

def get_mfa_totp(secret: str) -> pyotp.TOTP:
    return pyotp.TOTP(secret)

def verify_mfa_code(secret: str, code: str) -> bool:
    totp = pyotp.TOTP(secret)
    return totp.verify(code, valid_window=1)

def create_tokens_for_user(user: User, tenant_schema: str) -> dict:
    session_version = getattr(user, "session_version", 0) or 0
    access_token = create_access_token(
        user_id=str(user.id), tenant_schema=tenant_schema, role=user.role,
        session_version=session_version,
    )
    refresh_token = create_refresh_token(
        user_id=str(user.id), session_version=session_version
    )
    return {"access_token": access_token, "refresh_token": refresh_token}


RESET_TOKEN_TTL = 1800  # 30 minutes


async def create_password_reset_token(session: AsyncSession, email: str) -> str | None:
    result = await session.execute(select(User).where(User.email == email.lower(), User.is_active.is_(True)))
    user = result.scalar_one_or_none()
    if user is None:
        return None
    token = secrets.token_urlsafe(32)
    redis = get_redis()
    await redis.setex(f"pw_reset:{token}", RESET_TOKEN_TTL, str(user.id))
    return token


async def reset_password_with_token(session: AsyncSession, token: str, new_password: str) -> None:
    validate_password_strength(new_password)
    redis = get_redis()
    user_id = await redis.get(f"pw_reset:{token}")
    if user_id is None:
        raise AuthenticationError("Invalid or expired reset token")
    result = await session.execute(select(User).where(User.id == uuid.UUID(user_id), User.is_active.is_(True)))
    user = result.scalar_one_or_none()
    if user is None:
        raise AuthenticationError("User not found")
    user.password_hash = hash_password(new_password)
    user.session_version += 1
    user.failed_login_attempts = 0
    user.locked_until = None
    await session.flush()
    await redis.delete(f"pw_reset:{token}")


async def change_password(session: AsyncSession, user_id: str, current_password: str, new_password: str) -> None:
    validate_password_strength(new_password)
    result = await session.execute(select(User).where(User.id == uuid.UUID(user_id), User.is_active.is_(True)))
    user = result.scalar_one_or_none()
    if user is None:
        raise AuthenticationError("User not found")
    if not verify_password(current_password, user.password_hash):
        raise AuthenticationError("Current password is incorrect")
    user.password_hash = hash_password(new_password)
    user.session_version += 1
    await session.flush()
