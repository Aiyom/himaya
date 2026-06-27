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
from app.core.rate_limit import rate_limit_login
from app.core.responses import api_response
from app.core.security import create_access_token, decode_token
from app.modules.audit.service import log_audit
from app.modules.auth.models import User
from app.modules.auth.schemas import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    MFAConfirmRequest,
    MFAVerifyRequest,
    ResetPasswordRequest,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)
from app.modules.auth.service import (
    authenticate_user,
    change_password,
    create_password_reset_token,
    create_tokens_for_user,
    generate_mfa_secret,
    get_mfa_totp,
    register_user,
    reset_password_with_token,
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


@router.post("/register", dependencies=[Depends(rate_limit_login)])
async def register(
    request: UserRegisterRequest,
    req: Request,
    response: Response,
    session: AsyncSession = Depends(get_public_schema_session),
):
    try:
        tenant = await create_tenant(session, name=request.company_name)
        user = await register_user(session, request=request, tenant_id=tenant.id)
        tokens = create_tokens_for_user(user, tenant_schema=tenant.schema_name)
        ip = req.client.host if req.client else "unknown"
        await log_audit(session, str(user.id), "register", "user", ip)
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

@router.post("/login", dependencies=[Depends(rate_limit_login)])
async def login(
    request: UserLoginRequest,
    req: Request,
    response: Response,
    session: AsyncSession = Depends(get_public_schema_session),
):
    try:
        user = await authenticate_user(session, email=request.email, password=request.password)
        tenant = await _get_tenant_by_id(session, user.tenant_id)
        ip = req.client.host if req.client else "unknown"
        if user.mfa_enabled:
            await log_audit(session, str(user.id), "login_mfa_challenge", "user", ip)
            await session.commit()
            return api_response(
                data={
                    "requires_mfa": True,
                    "mfa_token": _create_mfa_token(user.id),
                }
            )
        tokens = create_tokens_for_user(user, tenant_schema=tenant.schema_name)
        await log_audit(session, str(user.id), "login", "user", ip)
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
async def logout(
    req: Request,
    response: Response,
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_public_schema_session),
):
    ip = req.client.host if req.client else "unknown"
    await log_audit(session, current_user["user_id"], "logout", "user", ip)
    await session.commit()
    _clear_refresh_cookie(response)
    return api_response(data={"message": "Logged out"})

@router.get("/me")
async def me(current_user: dict = Depends(get_current_user)):
    return api_response(data=current_user)


@router.post("/forgot-password", dependencies=[Depends(rate_limit_login)])
async def forgot_password(
    request: ForgotPasswordRequest,
    req: Request,
    session: AsyncSession = Depends(get_public_schema_session),
):
    token = await create_password_reset_token(session, request.email)
    if token:
        ip = req.client.host if req.client else "unknown"
        await log_audit(session, "system", "forgot_password", "user", ip, details={"email": request.email})
        await session.commit()
    return api_response(data={"message": "If the email exists, a reset link has been sent"})


@router.post("/reset-password", dependencies=[Depends(rate_limit_login)])
async def reset_password(
    request: ResetPasswordRequest,
    req: Request,
    session: AsyncSession = Depends(get_public_schema_session),
):
    await reset_password_with_token(session, request.token, request.new_password)
    ip = req.client.host if req.client else "unknown"
    await log_audit(session, "system", "reset_password", "user", ip)
    await session.commit()
    return api_response(data={"message": "Password has been reset"})


@router.post("/change-password")
async def change_password_endpoint(
    request: ChangePasswordRequest,
    req: Request,
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_public_schema_session),
):
    await change_password(session, current_user["user_id"], request.current_password, request.new_password)
    ip = req.client.host if req.client else "unknown"
    await log_audit(session, current_user["user_id"], "change_password", "user", ip)
    await session.commit()
    return api_response(data={"message": "Password changed"})


@router.post("/mfa/setup")
async def mfa_setup(
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_public_schema_session),
):
    user_id = uuid.UUID(current_user["user_id"])
    result = await session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise AuthenticationError("User not found")
    secret = generate_mfa_secret()
    user.mfa_secret = secret
    await session.commit()
    totp = get_mfa_totp(secret)
    uri = totp.provisioning_uri(name=user.email, issuer_name="Himaya")
    return api_response(data={"secret": secret, "otpauth_uri": uri})


@router.post("/mfa/enable")
async def mfa_enable(
    request: MFAConfirmRequest,
    req: Request,
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_public_schema_session),
):
    user_id = uuid.UUID(current_user["user_id"])
    result = await session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None or not user.mfa_secret:
        raise AuthenticationError("MFA setup not initiated")
    if not verify_mfa_code(user.mfa_secret, request.code):
        raise AuthenticationError("Invalid MFA code")
    user.mfa_enabled = True
    ip = req.client.host if req.client else "unknown"
    await log_audit(session, current_user["user_id"], "mfa_enable", "user", ip)
    await session.commit()
    return api_response(data={"message": "MFA enabled"})


@router.post("/mfa/disable")
async def mfa_disable(
    req: Request,
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_public_schema_session),
):
    user_id = uuid.UUID(current_user["user_id"])
    result = await session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise AuthenticationError("User not found")
    user.mfa_enabled = False
    user.mfa_secret = None
    ip = req.client.host if req.client else "unknown"
    await log_audit(session, current_user["user_id"], "mfa_disable", "user", ip)
    await session.commit()
    return api_response(data={"message": "MFA disabled"})


@router.get("/profile")
async def profile(
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_public_schema_session),
):
    user_id = uuid.UUID(current_user["user_id"])
    result = await session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise AuthenticationError("User not found")
    return api_response(data=UserResponse.model_validate(user, from_attributes=True).model_dump(mode="json"))
