import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import PublicBase


class ScanReportRecord(PublicBase):
    __tablename__ = "scan_reports"
    __table_args__ = {"schema": "public"}

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    agent_id: Mapped[str] = mapped_column(String(64), index=True)
    scan_id: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    tenant_schema: Mapped[str] = mapped_column(String(63), index=True)
    source_type: Mapped[str] = mapped_column(String(50))
    source_name: Mapped[str] = mapped_column(String(255))
    hmac_signature: Mapped[str] = mapped_column(String(128))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)


class ScanFindingRecord(PublicBase):
    __tablename__ = "scan_findings"
    __table_args__ = {"schema": "public"}

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    scan_report_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("public.scan_reports.id"), index=True)
    table_name: Mapped[str] = mapped_column(String(255), index=True)
    column_name: Mapped[str] = mapped_column(String(255))
    pii_type: Mapped[str] = mapped_column(String(50), index=True)
    count: Mapped[int] = mapped_column(Integer)
    nca_level: Mapped[int] = mapped_column(Integer, index=True)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    sample_detected: Mapped[bool] = mapped_column(default=False)
