from __future__ import annotations

from pydantic import BaseModel, Field


class EventDecision(BaseModel):
    status: str = Field(pattern="^(new|investigating|resolved|false_positive)$")
    resolution: str | None = Field(default=None, max_length=50)
    resolution_note: str | None = Field(default=None, max_length=2000)
    note: str | None = Field(default=None, max_length=2000)


class EventNote(BaseModel):
    note: str = Field(min_length=1, max_length=2000)
