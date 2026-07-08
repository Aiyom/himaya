import uuid

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_public_schema_session
from app.core.exceptions import AuthenticationError, ForbiddenError
from app.core.security import decode_token
from app.core.token_blacklist import is_token_blacklisted
from app.modules.auth.models import User
from app.modules.tenants.models import Tenant

_bearer = HTTPBearer(auto_error=False)

async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    session: AsyncSession = Depends(get_public_schema_session),
) -> dict:
    if not credentials:
        raise AuthenticationError()
    try:
        payload = decode_token(credentials.credentials)
    except ValueError:
        raise AuthenticationError("Invalid or expired token")
    if payload.get("type") != "access":
        raise AuthenticationError("Invalid token type")
    jti = payload.get("jti")
    if jti and await is_token_blacklisted(jti):
        raise AuthenticationError("Token has been revoked")
    try:
        user_id = uuid.UUID(payload["sub"])
    except (KeyError, TypeError, ValueError):
        raise AuthenticationError("Invalid token subject")
    result = await session.execute(
        select(User, Tenant)
        .join(Tenant, Tenant.id == User.tenant_id)
        .where(
            User.id == user_id,
            User.is_active.is_(True),
            Tenant.is_active.is_(True),
        )
    )
    row = result.one_or_none()
    if row is None:
        raise AuthenticationError("User or tenant is inactive")
    user, tenant = row
    if int(payload.get("ver", 0)) != user.session_version:
        raise AuthenticationError("Session has been revoked")
    return {
        "user_id": str(user.id),
        "tenant_schema": tenant.schema_name,
        "role": user.role,
    }

def require_role(*roles: str):
    async def _check(current_user: dict = Depends(get_current_user)) -> dict:
        if current_user["role"] not in roles:
            raise ForbiddenError("Insufficient permissions")
        return current_user
    return _check
