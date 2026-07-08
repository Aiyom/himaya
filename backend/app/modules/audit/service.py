from datetime import UTC, datetime
from typing import Any

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.models import AuditLog

logger = structlog.get_logger()

SENSITIVE_KEYS = {"password", "token", "secret", "api_key", "mfa_secret", "password_hash"}


def strip_sensitive_details(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: strip_sensitive_details(item)
            for key, item in value.items()
            if key.lower() not in SENSITIVE_KEYS
        }
    if isinstance(value, list):
        return [strip_sensitive_details(item) for item in value]
    return value


def build_audit_entry(
    user_id: str,
    action: str,
    resource_type: str,
    ip_address: str,
    resource_id: str | None = None,
    details: dict | None = None,
) -> dict:
    return {
        "user_id": user_id,
        "action": action,
        "resource_type": resource_type,
        "resource_id": resource_id,
        "ip_address": ip_address,
        "details": strip_sensitive_details(details) if details else None,
        "timestamp": datetime.now(UTC).isoformat(),
    }


async def log_audit(
    session: AsyncSession,
    user_id: str,
    action: str,
    resource_type: str,
    ip_address: str,
    resource_id: str | None = None,
    details: dict | None = None,
    tenant_id: str | None = None,
) -> None:
    try:
        entry = AuditLog(
            tenant_id=tenant_id,
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            ip_address=ip_address,
            details=strip_sensitive_details(details) if details else None,
        )
        session.add(entry)
        await session.flush()
    except Exception:
        logger.warning("audit_log_failed", action=action, resource_type=resource_type)
