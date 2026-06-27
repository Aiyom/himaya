import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class PolicyGenerateRequest(BaseModel):
    policy_type: str = Field(pattern="^(privacy|consent|retention|incident|employee)$")
    company_name: str = Field(min_length=1, max_length=255)
    sector: str = Field(default="عام", max_length=100)
    data_categories: list[str] = Field(default_factory=list)


class PolicyGenerateResponse(BaseModel):
    title: str
    language: str = "ar"
    content: str
    source: str = "template"


class PolicyHistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    policy_type: str
    title: str
    company_name: str
    sector: str
    source: str
    created_at: datetime
