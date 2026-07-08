from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DSRCreate(StrictModel):
    request_type: Literal["access", "correction", "deletion", "portability", "withdrawal"]
    subject_name: str = Field(min_length=1, max_length=255)
    subject_email: EmailStr
    due_at: datetime
    details: dict = Field(default_factory=dict)


class ConsentCreate(StrictModel):
    subject_ref: str = Field(min_length=1, max_length=255)
    purpose: str = Field(min_length=1, max_length=500)
    policy_version: str = Field(min_length=1, max_length=100)
    evidence: dict = Field(default_factory=dict)
    granted_at: datetime


class IncidentCreate(StrictModel):
    title: str = Field(min_length=1, max_length=255)
    severity: Literal["low", "medium", "high", "critical"]
    discovered_at: datetime
    details: dict = Field(default_factory=dict)


class RetentionCreate(StrictModel):
    data_category: str = Field(min_length=1, max_length=255)
    target_system: str = Field(min_length=1, max_length=255)
    action: Literal["delete", "anonymize", "archive"]
    scheduled_at: datetime
    legal_hold: bool = False


class VendorCreate(StrictModel):
    vendor_name: str = Field(min_length=1, max_length=255)
    risk_score: int = Field(default=0, ge=0, le=100)
    cross_border: bool = False
    transfer_country: str | None = Field(default=None, max_length=100)
    safeguards: str | None = Field(default=None, max_length=5000)
    answers: dict = Field(default_factory=dict)

    @model_validator(mode="after")
    def require_transfer_controls(self):
        if self.cross_border and (not self.transfer_country or not self.safeguards):
            raise ValueError("Cross-border vendors require country and safeguards")
        return self


class StatusUpdate(StrictModel):
    status: str = Field(min_length=1, max_length=30)
    identity_verified: bool | None = None
    evidence: dict | None = None
    authority_notified_at: datetime | None = None
    subjects_notified_at: datetime | None = None
    withdrawn_at: datetime | None = None
