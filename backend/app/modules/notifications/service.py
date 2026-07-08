import ipaddress
import socket
import uuid
from urllib.parse import urlparse

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError
from app.core.secret_store import decrypt_secret, encrypt_secret
from app.modules.notifications.email_sender import send_email
from app.modules.notifications.models import NotificationChannel
from app.modules.notifications.slack_sender import send_slack_message
from app.modules.notifications.templates import render_email, render_slack_blocks

logger = structlog.get_logger()


def _is_private_host(hostname: str) -> bool:
    try:
        addrs = socket.getaddrinfo(hostname, None)
        for family, _, _, _, sockaddr in addrs:
            ip = ipaddress.ip_address(sockaddr[0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                return True
    except (socket.gaierror, ValueError):
        return True
    return False


def _validate_webhook_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme not in ("https",):
        raise BadRequestError("Webhook URL must use HTTPS")
    hostname = parsed.hostname
    if not hostname:
        raise BadRequestError("Invalid webhook URL")
    if _is_private_host(hostname):
        raise BadRequestError("Webhook URL must not point to a private/internal address")


def _validate_smtp_host(host: str) -> None:
    if _is_private_host(host):
        raise BadRequestError("SMTP host must not point to a private/internal address")


CHANNEL_FIELDS = {
    "is_enabled",
    "smtp_host", "smtp_port", "smtp_user", "smtp_password",
    "smtp_use_tls", "from_email", "recipients",
    "slack_webhook_url", "slack_channel",
    "on_scan_complete", "on_critical_finding",
    "on_audit_alert", "on_remediation_request",
}


def _serialize(ch: NotificationChannel) -> dict:
    return {
        "id": str(ch.id),
        "tenant_id": str(ch.tenant_id),
        "channel_type": ch.channel_type,
        "is_enabled": ch.is_enabled,
        "smtp_host": ch.smtp_host,
        "smtp_port": ch.smtp_port,
        "smtp_user": ch.smtp_user,
        "smtp_password": "••••••••" if ch.smtp_password else None,
        "smtp_use_tls": ch.smtp_use_tls,
        "from_email": ch.from_email,
        "recipients": ch.recipients,
        "slack_webhook_url": "https://hooks.slack.com/services/••••••••" if ch.slack_webhook_url else None,
        "slack_channel": ch.slack_channel,
        "on_scan_complete": ch.on_scan_complete,
        "on_critical_finding": ch.on_critical_finding,
        "on_audit_alert": ch.on_audit_alert,
        "on_remediation_request": ch.on_remediation_request,
    }


async def get_channels(session: AsyncSession, tenant_id: uuid.UUID) -> list[dict]:
    result = await session.execute(
        select(NotificationChannel)
        .where(NotificationChannel.tenant_id == tenant_id)
        .order_by(NotificationChannel.channel_type)
    )
    return [_serialize(ch) for ch in result.scalars().all()]


async def upsert_channel(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    channel_type: str,
    data: dict,
) -> dict:
    result = await session.execute(
        select(NotificationChannel).where(
            NotificationChannel.tenant_id == tenant_id,
            NotificationChannel.channel_type == channel_type,
        )
    )
    ch = result.scalar_one_or_none()
    if ch is None:
        ch = NotificationChannel(tenant_id=tenant_id, channel_type=channel_type)
        session.add(ch)

    if "slack_webhook_url" in data and data["slack_webhook_url"]:
        _validate_webhook_url(data["slack_webhook_url"])
    if "smtp_host" in data and data["smtp_host"]:
        _validate_smtp_host(data["smtp_host"])

    for key, value in data.items():
        if key in CHANNEL_FIELDS:
            if (key == "smtp_password" and value == "••••••••") or (
                key == "slack_webhook_url"
                and value == "https://hooks.slack.com/services/••••••••"
            ):
                continue
            if key in ("smtp_password", "slack_webhook_url"):
                value = encrypt_secret(value)
            setattr(ch, key, value)

    await session.commit()
    await session.refresh(ch)
    return _serialize(ch)


async def test_channel(
    session: AsyncSession, tenant_id: uuid.UUID, channel_type: str
) -> dict:
    result = await session.execute(
        select(NotificationChannel).where(
            NotificationChannel.tenant_id == tenant_id,
            NotificationChannel.channel_type == channel_type,
        )
    )
    ch = result.scalar_one_or_none()
    if ch is None:
        return {"success": False, "error": "Channel not configured"}

    if channel_type == "email":
        if not ch.smtp_host or not ch.from_email or not ch.recipients:
            return {"success": False, "error": "SMTP not fully configured"}
        _validate_smtp_host(ch.smtp_host)
        ok = await send_email(
            smtp_host=ch.smtp_host,
            smtp_port=ch.smtp_port or 587,
            smtp_user=ch.smtp_user,
            smtp_password=decrypt_secret(ch.smtp_password),
            use_tls=ch.smtp_use_tls,
            from_email=ch.from_email,
            to_emails=ch.recipients,
            subject="Himaya — Test notification / إشعار تجريبي",
            body_html=render_email("test", {}),
        )
        return {"success": ok, "error": None if ok else "Failed to send email"}

    if channel_type == "slack":
        if not ch.slack_webhook_url:
            return {"success": False, "error": "Webhook URL not set"}
        webhook_url = decrypt_secret(ch.slack_webhook_url)
        if not webhook_url:
            return {"success": False, "error": "Webhook URL not set"}
        _validate_webhook_url(webhook_url)
        ok = await send_slack_message(
            webhook_url=webhook_url,
            channel=ch.slack_channel,
            text="✅ Himaya test notification — التكامل يعمل!",
        )
        return {"success": ok, "error": None if ok else "Failed to send Slack message"}

    return {"success": False, "error": "Unknown channel type"}


async def dispatch_notification(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    event_type: str,
    context: dict,
) -> None:
    result = await session.execute(
        select(NotificationChannel).where(
            NotificationChannel.tenant_id == tenant_id,
            NotificationChannel.is_enabled.is_(True),
        )
    )
    channels = result.scalars().all()

    event_flag_map = {
        "scan_complete": "on_scan_complete",
        "critical_finding": "on_critical_finding",
        "audit_alert": "on_audit_alert",
        "remediation_request": "on_remediation_request",
    }
    flag = event_flag_map.get(event_type)
    if not flag:
        return

    for ch in channels:
        if not getattr(ch, flag, False):
            continue

        if ch.channel_type == "email" and ch.smtp_host and ch.from_email and ch.recipients:
            _validate_smtp_host(ch.smtp_host)
            subject, body = render_email(event_type, context)
            await send_email(
                smtp_host=ch.smtp_host,
                smtp_port=ch.smtp_port or 587,
                smtp_user=ch.smtp_user,
                smtp_password=decrypt_secret(ch.smtp_password),
                use_tls=ch.smtp_use_tls,
                from_email=ch.from_email,
                to_emails=ch.recipients,
                subject=subject,
                body_html=body,
            )

        elif ch.channel_type == "slack" and ch.slack_webhook_url:
            webhook_url = decrypt_secret(ch.slack_webhook_url)
            if not webhook_url:
                continue
            _validate_webhook_url(webhook_url)
            text, blocks = render_slack_blocks(event_type, context)
            await send_slack_message(
                webhook_url=webhook_url,
                channel=ch.slack_channel,
                text=text,
                blocks=blocks,
            )
