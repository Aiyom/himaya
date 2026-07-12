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
    status: Mapped[str] = mapped_column(String(30), default="new", index=True)
    assignee_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    resolution: Mapped[str | None] = mapped_column(String(50), nullable=True)
    resolution_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    investigation_notes: Mapped[list] = mapped_column(JSONB, default=list)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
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


class RemediationRequestRecord(PublicBase):
    __tablename__ = "remediation_requests"
    __table_args__ = {"schema": "public"}

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    agent_id: Mapped[str] = mapped_column(String(64), index=True)
    tenant_schema: Mapped[str] = mapped_column(String(63), index=True)
    finding: Mapped[dict] = mapped_column(JSONB)
    finding_check_name: Mapped[str] = mapped_column(String(100), index=True)
    remediation_type: Mapped[str] = mapped_column(String(100))
    risk_level: Mapped[int] = mapped_column(Integer)
    steps: Mapped[list] = mapped_column(JSONB)
    rollback_steps: Mapped[list] = mapped_column(JSONB)
    dry_run_result: Mapped[str | None] = mapped_column(Text, nullable=True)
    impact: Mapped[str] = mapped_column(Text)
    downtime_estimate: Mapped[str] = mapped_column(String(255))
    expected_after: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), index=True)
    approved_by: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    execution_result: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
