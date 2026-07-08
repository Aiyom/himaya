from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class CompanyProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str | None = Field(default=None, min_length=1, max_length=255)
    industry: str | None = Field(default=None, max_length=100)
    city: str | None = Field(default=None, max_length=100)
    employee_count: int | None = Field(default=None, ge=0, le=10_000_000)
    ceo_name: str | None = Field(default=None, max_length=255)
    ceo_email: EmailStr | None = None
    ceo_phone: str | None = Field(default=None, max_length=50)
    it_head_name: str | None = Field(default=None, max_length=255)
    it_head_email: EmailStr | None = None
    it_head_phone: str | None = Field(default=None, max_length=50)
    subscription_plan: str | None = Field(default=None, max_length=50)
    subscription_status: str | None = Field(default=None, max_length=50)
    subscription_start: datetime | None = None
    subscription_end: datetime | None = None
    notes: str | None = Field(default=None, max_length=5000)


class PlanUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    key: str | None = Field(default=None, min_length=1, max_length=50)
    name_ar: str | None = Field(default=None, max_length=100)
    name_en: str | None = Field(default=None, max_length=100)
    name_ru: str | None = Field(default=None, max_length=100)
    color: str | None = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")
    monthly_price: int | None = Field(default=None, ge=0)
    yearly_price: int | None = Field(default=None, ge=0)
    max_agents: int | None = Field(default=None, ge=-1)
    max_users: int | None = Field(default=None, ge=-1)
    max_databases: int | None = Field(default=None, ge=-1)
    features: list[str] | None = Field(default=None, max_length=100)
    is_active: bool | None = None
    sort_order: int | None = Field(default=None, ge=0)
