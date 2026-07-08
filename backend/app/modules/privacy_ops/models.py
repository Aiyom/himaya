import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import PublicBase


class TenantRecord(PublicBase):
    __abstract__ = True
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tenant_schema: Mapped[str] = mapped_column(String(63), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class DSRRequest(TenantRecord):
    __tablename__ = "dsr_requests"
    __table_args__ = {"schema": "public"}
    request_type: Mapped[str] = mapped_column(String(30), index=True)
    subject_name: Mapped[str] = mapped_column(String(255))
    subject_email: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(30), default="received", index=True)
    identity_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    details: Mapped[dict] = mapped_column(JSONB, default=dict)


class ConsentRecord(TenantRecord):
    __tablename__ = "consent_records"
    __table_args__ = {"schema": "public"}
    subject_ref: Mapped[str] = mapped_column(String(255), index=True)
    purpose: Mapped[str] = mapped_column(String(500))
    policy_version: Mapped[str] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(20), default="granted", index=True)
    evidence: Mapped[dict] = mapped_column(JSONB, default=dict)
    granted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class IncidentRecord(TenantRecord):
    __tablename__ = "privacy_incidents"
    __table_args__ = {"schema": "public"}
    title: Mapped[str] = mapped_column(String(255))
    severity: Mapped[str] = mapped_column(String(20), index=True)
    status: Mapped[str] = mapped_column(String(30), default="open", index=True)
    discovered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    notification_due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    authority_notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    subjects_notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    details: Mapped[dict] = mapped_column(JSONB, default=dict)


class RetentionTask(TenantRecord):
    __tablename__ = "retention_tasks"
    __table_args__ = {"schema": "public"}
    data_category: Mapped[str] = mapped_column(String(255))
    target_system: Mapped[str] = mapped_column(String(255))
    action: Mapped[str] = mapped_column(String(30))
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    status: Mapped[str] = mapped_column(String(30), default="scheduled", index=True)
    legal_hold: Mapped[bool] = mapped_column(Boolean, default=False)
    evidence: Mapped[dict] = mapped_column(JSONB, default=dict)


class VendorAssessment(TenantRecord):
    __tablename__ = "vendor_assessments"
    __table_args__ = {"schema": "public"}
    vendor_name: Mapped[str] = mapped_column(String(255), index=True)
    risk_score: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(30), default="draft", index=True)
    cross_border: Mapped[bool] = mapped_column(Boolean, default=False)
    transfer_country: Mapped[str | None] = mapped_column(String(100))
    safeguards: Mapped[str | None] = mapped_column(Text)
    answers: Mapped[dict] = mapped_column(JSONB, default=dict)
