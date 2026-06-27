import uuid

from pydantic import BaseModel, ConfigDict, Field


class ProcessingActivityCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    purpose: str = Field(min_length=1)
    legal_basis: str = Field(min_length=1, max_length=255)
    data_categories: list[str] = Field(default_factory=list)
    recipients: list[str] = Field(default_factory=list)
    retention_period: str = "غير محدد"


class ProcessingActivityUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=255)
    purpose: str | None = Field(None, min_length=1)
    legal_basis: str | None = Field(None, min_length=1, max_length=255)
    data_categories: list[str] | None = None
    recipients: list[str] | None = None
    retention_period: str | None = None


class ProcessingActivityResponse(ProcessingActivityCreate):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
