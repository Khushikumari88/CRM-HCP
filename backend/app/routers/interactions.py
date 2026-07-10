from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload

from app.agent.tools import _extract_from_notes
from app.database import get_db
from app.models.hcp import HCP
from app.models.interaction import Interaction
from app.schemas.interaction import (
    InteractionCreate,
    InteractionListResponse,
    InteractionResponse,
    InteractionUpdate,
)

router = APIRouter(prefix="/api/interactions", tags=["Interactions"])


@router.get("", response_model=InteractionListResponse)
def list_interactions(
    hcp_id: int | None = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    query = db.query(Interaction).options(joinedload(Interaction.hcp))
    if hcp_id:
        query = query.filter(Interaction.hcp_id == hcp_id)
    total = query.count()
    items = (
        query.order_by(Interaction.interaction_date.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return InteractionListResponse(items=items, total=total)


@router.get("/{interaction_id}", response_model=InteractionResponse)
def get_interaction(interaction_id: int, db: Session = Depends(get_db)):
    interaction = (
        db.query(Interaction)
        .options(joinedload(Interaction.hcp))
        .filter(Interaction.id == interaction_id)
        .first()
    )
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return interaction


@router.post("", response_model=InteractionResponse, status_code=201)
def create_interaction(payload: InteractionCreate, db: Session = Depends(get_db)):
    hcp = db.query(HCP).filter(HCP.id == payload.hcp_id).first()
    if not hcp:
        raise HTTPException(status_code=404, detail="HCP not found")

    data = payload.model_dump()
    ai_summary = None

    if payload.raw_notes:
        extracted = _extract_from_notes(
            payload.raw_notes, f"{hcp.first_name} {hcp.last_name}"
        )
        ai_summary = extracted.get("ai_summary")
        if not data.get("products_discussed") and extracted.get("products_discussed"):
            data["products_discussed"] = extracted["products_discussed"]
        if not data.get("key_topics") and extracted.get("key_topics"):
            data["key_topics"] = extracted["key_topics"]
        if not data.get("sentiment") and extracted.get("sentiment"):
            data["sentiment"] = extracted["sentiment"]
        if not data.get("outcome") and extracted.get("outcome"):
            data["outcome"] = extracted["outcome"]

    interaction = Interaction(**data, ai_summary=ai_summary)
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return (
        db.query(Interaction)
        .options(joinedload(Interaction.hcp))
        .filter(Interaction.id == interaction.id)
        .first()
    )


@router.patch("/{interaction_id}", response_model=InteractionResponse)
def update_interaction(
    interaction_id: int, payload: InteractionUpdate, db: Session = Depends(get_db)
):
    interaction = (
        db.query(Interaction)
        .options(joinedload(Interaction.hcp))
        .filter(Interaction.id == interaction_id)
        .first()
    )
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")

    updates = payload.model_dump(exclude_unset=True)
    if "raw_notes" in updates and updates["raw_notes"]:
        hcp_name = (
            f"{interaction.hcp.first_name} {interaction.hcp.last_name}"
            if interaction.hcp
            else ""
        )
        extracted = _extract_from_notes(updates["raw_notes"], hcp_name)
        updates["ai_summary"] = extracted.get("ai_summary", interaction.ai_summary)

    for key, value in updates.items():
        setattr(interaction, key, value)

    db.commit()
    db.refresh(interaction)
    return interaction


@router.delete("/{interaction_id}", status_code=204)
def delete_interaction(interaction_id: int, db: Session = Depends(get_db)):
    interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    db.delete(interaction)
    db.commit()
