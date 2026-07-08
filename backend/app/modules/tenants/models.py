import uuid
from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import PublicBase


class Tenant(PublicBase):
    __tablename__ = "tenants"
    __table_args__ = {"schema": "public"}

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255))
    schema_name: Mapped[str] = mapped_column(String(63), unique=True, index=True)
    is_active: Mapped[bool] = mapped_column(default=True)
    is_internal: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    industry: Mapped[str | None] = mapped_column(String(100))
    city: Mapped[str | None] = mapped_column(String(100))
    employee_count: Mapped[int | None] = mapped_column(Integer)

    ceo_name: Mapped[str | None] = mapped_column(String(255))
    ceo_email: Mapped[str | None] = mapped_column(String(255))
    ceo_phone: Mapped[str | None] = mapped_column(String(50))

    it_head_name: Mapped[str | None] = mapped_column(String(255))
    it_head_email: Mapped[str | None] = mapped_column(String(255))
    it_head_phone: Mapped[str | None] = mapped_column(String(50))

    subscription_plan: Mapped[str] = mapped_column(String(50), default="demo")
    subscription_status: Mapped[str] = mapped_column(String(50), default="trial")
    subscription_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    subscription_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    notes: Mapped[str | None] = mapped_column(Text)
