from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.hcp import HCPResponse


class InteractionBase(BaseModel):
    hcp_id: int
    interaction_type: str = Field(..., description="call, visit, email, or conference")
    interaction_date: date
    duration_minutes: int | None = None
    products_discussed: str | None = None
    key_topics: str | None = None
    sentiment: str | None = None
    outcome: str | None = None
    follow_up_required: bool = False
    follow_up_date: date | None = None
    raw_notes: str | None = None
    logged_by: str | None = None
    source: str = "form"


class InteractionCreate(InteractionBase):
    pass


class InteractionUpdate(BaseModel):
    interaction_type: str | None = None
    interaction_date: date | None = None
    duration_minutes: int | None = None
    products_discussed: str | None = None
    key_topics: str | None = None
    sentiment: str | None = None
    outcome: str | None = None
    follow_up_required: bool | None = None
    follow_up_date: date | None = None
    raw_notes: str | None = None
    ai_summary: str | None = None


class InteractionResponse(InteractionBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ai_summary: str | None = None
    created_at: datetime
    updated_at: datetime
    hcp: HCPResponse | None = None


class InteractionListResponse(BaseModel):
    items: list[InteractionResponse]
    total: int
