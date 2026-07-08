import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import PublicBase


class NotificationChannel(PublicBase):
    __tablename__ = "notification_channels"
    __table_args__ = {"schema": "public"}

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(index=True)
    channel_type: Mapped[str] = mapped_column(String(20))  # "email" | "slack"
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=False)

    # email
    smtp_host: Mapped[str | None] = mapped_column(String(255))
    smtp_port: Mapped[int | None] = mapped_column()
    smtp_user: Mapped[str | None] = mapped_column(String(255))
    smtp_password: Mapped[str | None] = mapped_column(Text)
    smtp_use_tls: Mapped[bool] = mapped_column(Boolean, default=True)
    from_email: Mapped[str | None] = mapped_column(String(255))
    recipients: Mapped[list | None] = mapped_column(JSONB)

    # slack
    slack_webhook_url: Mapped[str | None] = mapped_column(Text)
    slack_channel: Mapped[str | None] = mapped_column(String(100))

    # what events to notify about
    on_scan_complete: Mapped[bool] = mapped_column(Boolean, default=True)
    on_critical_finding: Mapped[bool] = mapped_column(Boolean, default=True)
    on_audit_alert: Mapped[bool] = mapped_column(Boolean, default=True)
    on_remediation_request: Mapped[bool] = mapped_column(Boolean, default=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
