from datetime import UTC, datetime, timedelta
import uuid

import jwt
from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_public_schema_session
from app.core.dependencies import get_current_user
from app.core.exceptions import AuthenticationError, NotFoundError
from app.core.responses import api_response
from app.core.security import create_access_token, decode_token
from app.modules.auth.models import User
from app.modules.auth.schemas import MFAVerifyRequest, UserLoginRequest, UserRegisterRequest, UserResponse
from app.modules.auth.service import (
    authenticate_user,
    create_tokens_for_user,
    register_user,
    verify_mfa_code,
)
from app.modules.tenants.models import Tenant
from app.modules.tenants.service import create_tenant

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


REFRESH_COOKIE_NAME = "himaya_refresh_token"


def _set_refresh_cookie(response: Response, refresh_token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=not settings.is_dev,
        samesite="lax",
        max_age=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        path="/api/v1/auth",
    )


def _clear_refresh_cookie(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        httponly=True,
        secure=not settings.is_dev,
        samesite="lax",
        path="/api/v1/auth",
    )


async def _get_tenant_by_id(session: AsyncSession, tenant_id) -> Tenant:
    result = await session.execute(select(Tenant).where(Tenant.id == tenant_id, Tenant.is_active.is_(True)))
    tenant = result.scalar_one_or_none()
    if tenant is None:
        raise NotFoundError("Tenant not found")
    return tenant


def _create_mfa_token(user_id: uuid.UUID) -> str:
    settings = get_settings()
    now = datetime.now(UTC)
    return jwt.encode(
        {
            "sub": str(user_id),
            "type": "mfa",
            "iat": now,
            "exp": now + timedelta(minutes=5),
        },
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )


@router.post("/register")
async def register(
    request: UserRegisterRequest,
    response: Response,
    session: AsyncSession = Depends(get_public_schema_session),
):
    try:
        tenant = await create_tenant(session, name=request.company_name)
        user = await register_user(session, request=request, tenant_id=tenant.id)
        tokens = create_tokens_for_user(user, tenant_schema=tenant.schema_name)
        await session.commit()
    except Exception:
        await session.rollback()
        raise

    _set_refresh_cookie(response, tokens["refresh_token"])
    return api_response(
        data={
            "access_token": tokens["access_token"],
            "token_type": "bearer",
            "user": UserResponse.model_validate(user, from_attributes=True).model_dump(mode="json"),
            "tenant_schema": tenant.schema_name,
        }
    )

@router.post("/login")
async def login(
    request: UserLoginRequest,
    response: Response,
    session: AsyncSession = Depends(get_public_schema_session),
):
    try:
        user = await authenticate_user(session, email=request.email, password=request.password)
        tenant = await _get_tenant_by_id(session, user.tenant_id)
        if user.mfa_enabled:
            await session.commit()
            return api_response(
                data={
                    "requires_mfa": True,
                    "mfa_token": _create_mfa_token(user.id),
                }
            )
        tokens = create_tokens_for_user(user, tenant_schema=tenant.schema_name)
        await session.commit()
    except Exception:
        await session.rollback()
        raise

    _set_refresh_cookie(response, tokens["refresh_token"])
    return api_response(
        data={
            "access_token": tokens["access_token"],
            "token_type": "bearer",
            "user": UserResponse.model_validate(user, from_attributes=True).model_dump(mode="json"),
            "tenant_schema": tenant.schema_name,
            "requires_mfa": False,
        }
    )


@router.post("/mfa/verify")
async def verify_mfa(
    request: MFAVerifyRequest,
    response: Response,
    session: AsyncSession = Depends(get_public_schema_session),
):
    settings = get_settings()
    try:
        payload = jwt.decode(
            request.mfa_token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
    except jwt.PyJWTError:
        raise AuthenticationError("Invalid or expired MFA challenge")
    if payload.get("type") != "mfa":
        raise AuthenticationError("Invalid MFA challenge")
    try:
        user_id = uuid.UUID(payload["sub"])
    except (TypeError, ValueError):
        raise AuthenticationError("Invalid MFA challenge subject")

    result = await session.execute(select(User).where(User.id == user_id, User.is_active.is_(True)))
    user = result.scalar_one_or_none()
    if user is None or not user.mfa_enabled or not user.mfa_secret:
        raise AuthenticationError("MFA is not configured")
    if not verify_mfa_code(user.mfa_secret, request.code):
        raise AuthenticationError("Invalid MFA code")

    tenant = await _get_tenant_by_id(session, user.tenant_id)
    tokens = create_tokens_for_user(user, tenant_schema=tenant.schema_name)
    _set_refresh_cookie(response, tokens["refresh_token"])
    return api_response(
        data={
            "access_token": tokens["access_token"],
            "token_type": "bearer",
            "user": UserResponse.model_validate(user, from_attributes=True).model_dump(mode="json"),
            "tenant_schema": tenant.schema_name,
        }
    )

@router.post("/refresh")
async def refresh(
    request: Request,
    session: AsyncSession = Depends(get_public_schema_session),
):
    refresh_token = request.cookies.get(REFRESH_COOKIE_NAME)
    if not refresh_token:
        raise AuthenticationError("Refresh token missing")

    try:
        payload = decode_token(refresh_token)
    except ValueError:
        raise AuthenticationError("Invalid or expired refresh token")

    if payload.get("type") != "refresh":
        raise AuthenticationError("Invalid token type")

    try:
        user_id = uuid.UUID(payload["sub"])
    except (TypeError, ValueError):
        raise AuthenticationError("Invalid refresh token subject")

    user_result = await session.execute(select(User).where(User.id == user_id, User.is_active.is_(True)))
    user = user_result.scalar_one_or_none()
    if user is None:
        raise AuthenticationError("User not found")
    tenant = await _get_tenant_by_id(session, user.tenant_id)
    access_token = create_access_token(
        user_id=str(user.id),
        tenant_schema=tenant.schema_name,
        role=user.role,
    )
    return api_response(data={"access_token": access_token, "token_type": "bearer"})

@router.post("/logout")
async def logout(response: Response, current_user: dict = Depends(get_current_user)):
    _clear_refresh_cookie(response)
    return api_response(data={"message": "Logged out"})

@router.get("/me")
async def me(current_user: dict = Depends(get_current_user)):
    return api_response(data=current_user)
