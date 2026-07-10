from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.agent.graph import build_agent_graph, messages_from_request
from app.agent.tools import _extract_from_notes
from app.database import get_db
from app.models.hcp import HCP
from app.schemas.agent import AgentChatRequest, AgentChatResponse, SeedResponse, SummarizeRequest, SummarizeResponse

router = APIRouter(prefix="/api/agent", tags=["AI Agent"])


@router.post("/chat", response_model=AgentChatResponse)
def agent_chat(payload: AgentChatRequest, db: Session = Depends(get_db)):
    if not payload.messages:
        raise HTTPException(status_code=400, detail="At least one message required")

    thread_id = payload.thread_id or str(uuid.uuid4())
    graph = build_agent_graph(db, logged_by=payload.logged_by or "field_rep")

    messages = messages_from_request([m.model_dump() for m in payload.messages])
    if payload.hcp_id:
        hcp = db.query(HCP).filter(HCP.id == payload.hcp_id).first()
        if hcp:
            context = (
                f"[Context: Currently logging for HCP id={hcp.id}, "
                f"Dr. {hcp.first_name} {hcp.last_name}, {hcp.specialty or 'N/A'}]"
            )
            messages[-1].content = f"{context}\n\n{messages[-1].content}"

    result = graph.invoke(
        {
            "messages": messages,
            "last_interaction_id": None,
            "tool_results": [],
        }
    )

    reply = ""
    for msg in reversed(result["messages"]):
        if hasattr(msg, "content") and msg.type == "ai" and msg.content:
            reply = msg.content
            break

    tool_calls = []
    for msg in result["messages"]:
        if hasattr(msg, "tool_calls") and msg.tool_calls:
            for tc in msg.tool_calls:
                tool_calls.append({"name": tc["name"], "args": tc["args"]})

    return AgentChatResponse(
        reply=reply,
        thread_id=thread_id,
        tool_calls=tool_calls,
        interaction_id=result.get("last_interaction_id"),
        extracted_fields=result.get("tool_results")[-1] if result.get("tool_results") else None,
    )


@router.post("/summarize", response_model=SummarizeResponse)
def summarize_notes(payload: SummarizeRequest):
    extracted = _extract_from_notes(payload.raw_notes, payload.hcp_name or "")
    return SummarizeResponse(
        summary=extracted.get("ai_summary", ""),
        extracted=extracted,
    )


@router.post("/seed", response_model=SeedResponse)
def seed_sample_data(db: Session = Depends(get_db)):
    if db.query(HCP).count() > 0:
        return SeedResponse(message="Database already seeded", hcps_created=0)

    sample_hcps = [
        HCP(
            npi="1234567890",
            first_name="Sarah",
            last_name="Chen",
            specialty="Cardiology",
            institution="Metro Heart Institute",
            city="Boston",
            state="MA",
            email="s.chen@metroheart.org",
        ),
        HCP(
            npi="0987654321",
            first_name="James",
            last_name="Patel",
            specialty="Oncology",
            institution="University Cancer Center",
            city="Chicago",
            state="IL",
            email="j.patel@ucc.edu",
        ),
        HCP(
            npi="1122334455",
            first_name="Emily",
            last_name="Rodriguez",
            specialty="Endocrinology",
            institution="Diabetes Care Associates",
            city="Houston",
            state="TX",
            email="e.rodriguez@dca.com",
        ),
    ]
    db.add_all(sample_hcps)
    db.commit()
    return SeedResponse(message="Sample HCPs created", hcps_created=len(sample_hcps))
