from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl


class NotificationChannelUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_enabled: bool | None = None
    smtp_host: str | None = Field(default=None, min_length=1, max_length=255)
    smtp_port: int | None = Field(default=None, ge=1, le=65535)
    smtp_user: str | None = Field(default=None, max_length=255)
    smtp_password: str | None = Field(default=None, max_length=1024)
    smtp_use_tls: bool | None = None
    from_email: EmailStr | None = None
    recipients: list[EmailStr] | None = Field(default=None, max_length=100)
    slack_webhook_url: HttpUrl | None = None
    slack_channel: str | None = Field(default=None, max_length=100)
    on_scan_complete: bool | None = None
    on_critical_finding: bool | None = None
    on_audit_alert: bool | None = None
    on_remediation_request: bool | None = None
