from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


class HCPBase(BaseModel):
    npi: str | None = None
    first_name: str
    last_name: str
    specialty: str | None = None
    institution: str | None = None
    city: str | None = None
    state: str | None = None
    email: str | None = None
    notes: str | None = None


class HCPCreate(HCPBase):
    pass


class HCPResponse(HCPBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime


class HCPListResponse(BaseModel):
    items: list[HCPResponse]
    total: int
