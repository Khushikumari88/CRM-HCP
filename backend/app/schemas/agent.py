from __future__ import annotations

from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: Literal["user", "assistant", "system"]
    content: str


class AgentChatRequest(BaseModel):
    messages: list[ChatMessage]
    hcp_id: int | None = None
    logged_by: str | None = "field_rep"
    thread_id: str | None = None


class AgentChatResponse(BaseModel):
    reply: str
    thread_id: str
    tool_calls: list[dict] = Field(default_factory=list)
    interaction_id: int | None = None
    extracted_fields: dict | None = None


class SummarizeRequest(BaseModel):
    raw_notes: str
    hcp_name: str | None = None


class SummarizeResponse(BaseModel):
    summary: str
    extracted: dict


class SeedResponse(BaseModel):
    message: str
    hcps_created: int
