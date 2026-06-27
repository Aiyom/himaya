import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import PublicBase


class ComplianceReportRecord(PublicBase):
    __tablename__ = "compliance_reports"
    __table_args__ = {"schema": "public"}

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    agent_id: Mapped[str] = mapped_column(String(64), index=True)
    tenant_schema: Mapped[str] = mapped_column(String(63), index=True)
    framework_scores: Mapped[list] = mapped_column(JSONB)
    score_percent: Mapped[float] = mapped_column(Float)
    passed_controls: Mapped[int] = mapped_column(Integer)
    failed_controls: Mapped[int] = mapped_column(Integer)
    manual_controls: Mapped[int] = mapped_column(Integer)
    hmac_signature: Mapped[str] = mapped_column(String(128))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )


class AuditFindingRecord(PublicBase):
    __tablename__ = "audit_findings"
    __table_args__ = {"schema": "public"}

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    compliance_report_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("public.compliance_reports.id"), index=True
    )
    auditor: Mapped[str] = mapped_column(String(50))
    check_name: Mapped[str] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(30))
    severity: Mapped[str] = mapped_column(String(30))
    detail: Mapped[str] = mapped_column(Text)
    evidence: Mapped[dict] = mapped_column(JSONB)
    controls: Mapped[list] = mapped_column(JSONB)


class AgentEventRecord(PublicBase):
    __tablename__ = "agent_events"
    __table_args__ = {"schema": "public"}

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    agent_id: Mapped[str] = mapped_column(String(64), index=True)
    tenant_schema: Mapped[str] = mapped_column(String(63), index=True)
    event_type: Mapped[str] = mapped_column(String(100))
    severity: Mapped[str] = mapped_column(String(30))
    risk_score: Mapped[int] = mapped_column(Integer)
    details: Mapped[dict] = mapped_column(JSONB)
    related_controls: Mapped[list] = mapped_column(JSONB)
    recommended_action: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )


class AgentHeartbeatRecord(PublicBase):
    __tablename__ = "agent_heartbeats"
    __table_args__ = {"schema": "public"}

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    agent_id: Mapped[str] = mapped_column(String(64), index=True)
    tenant_schema: Mapped[str] = mapped_column(String(63), index=True)
    metrics: Mapped[dict] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
