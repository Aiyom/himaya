import uuid
from datetime import datetime

from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import PublicBase


class ProcessingActivity(PublicBase):
    __tablename__ = "processing_activities"
    __table_args__ = {"schema": "public"}

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tenant_schema: Mapped[str] = mapped_column(String(63), index=True)
    name: Mapped[str] = mapped_column(String(255))
    purpose: Mapped[str] = mapped_column(Text)
    legal_basis: Mapped[str] = mapped_column(String(255))
    data_categories: Mapped[list] = mapped_column(JSONB, default=list)
    recipients: Mapped[list] = mapped_column(JSONB, default=list)
    retention_period: Mapped[str] = mapped_column(String(255), default="غير محدد")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
