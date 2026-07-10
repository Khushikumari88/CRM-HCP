from __future__ import annotations

import json
from datetime import date, datetime
from typing import Any

from langchain_core.tools import tool
from sqlalchemy.orm import Session

from app.agent.llm import get_context_llm, get_llm
from app.models.hcp import HCP
from app.models.interaction import Interaction


def _serialize_interaction(i: Interaction) -> dict[str, Any]:
    return {
        "id": i.id,
        "hcp_id": i.hcp_id,
        "hcp_name": f"{i.hcp.first_name} {i.hcp.last_name}" if i.hcp else None,
        "interaction_type": i.interaction_type,
        "interaction_date": i.interaction_date.isoformat(),
        "duration_minutes": i.duration_minutes,
        "products_discussed": i.products_discussed,
        "key_topics": i.key_topics,
        "sentiment": i.sentiment,
        "outcome": i.outcome,
        "follow_up_required": i.follow_up_required,
        "follow_up_date": i.follow_up_date.isoformat() if i.follow_up_date else None,
        "raw_notes": i.raw_notes,
        "ai_summary": i.ai_summary,
        "source": i.source,
    }


def _extract_from_notes(raw_notes: str, hcp_name: str = "") -> dict[str, Any]:
    """Use LLM to extract structured fields and summarize free-text notes."""
    llm = get_llm()
    prompt = f"""You are a life sciences CRM assistant. Extract structured data from field rep notes.

HCP: {hcp_name or "Unknown"}
Notes:
{raw_notes}

Return ONLY valid JSON with these keys:
- interaction_type: one of call, visit, email, conference
- products_discussed: comma-separated product names or null
- key_topics: comma-separated topics or null
- sentiment: positive, neutral, or negative
- outcome: brief outcome description
- follow_up_required: boolean
- follow_up_date: YYYY-MM-DD or null
- ai_summary: 2-3 sentence professional summary for CRM records
"""
    response = llm.invoke(prompt)
    content = response.content.strip()
    if content.startswith("```"):
        content = content.split("```")[1]
        if content.startswith("json"):
            content = content[4:]
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        return {
            "interaction_type": "call",
            "ai_summary": content[:500],
            "sentiment": "neutral",
            "follow_up_required": False,
        }


def create_tools(db: Session, logged_by: str = "field_rep", source: str = "chat"):
    """Factory that binds DB session to LangGraph tools."""

    @tool
    def log_interaction(
        hcp_id: int,
        raw_notes: str,
        interaction_type: str = "call",
        interaction_date: str | None = None,
        duration_minutes: int | None = None,
    ) -> str:
        """
        Log a new HCP interaction. Uses the LLM to summarize raw_notes and extract
        entities (products, topics, sentiment, follow-up). Call when the rep describes
        a completed visit, call, email, or conference interaction.
        """
        hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
        if not hcp:
            return json.dumps({"error": f"HCP id {hcp_id} not found"})

        hcp_name = f"{hcp.first_name} {hcp.last_name}"
        extracted = _extract_from_notes(raw_notes, hcp_name)

        parsed_date = date.today()
        if interaction_date:
            try:
                parsed_date = date.fromisoformat(interaction_date)
            except ValueError:
                pass

        interaction = Interaction(
            hcp_id=hcp_id,
            interaction_type=extracted.get("interaction_type") or interaction_type,
            interaction_date=parsed_date,
            duration_minutes=duration_minutes,
            products_discussed=extracted.get("products_discussed"),
            key_topics=extracted.get("key_topics"),
            sentiment=extracted.get("sentiment"),
            outcome=extracted.get("outcome"),
            follow_up_required=bool(extracted.get("follow_up_required", False)),
            follow_up_date=(
                date.fromisoformat(extracted["follow_up_date"])
                if extracted.get("follow_up_date")
                else None
            ),
            raw_notes=raw_notes,
            ai_summary=extracted.get("ai_summary"),
            logged_by=logged_by,
            source=source,
        )
        db.add(interaction)
        db.commit()
        db.refresh(interaction)
        return json.dumps({"success": True, "interaction": _serialize_interaction(interaction)})

    @tool
    def edit_interaction(
        interaction_id: int,
        raw_notes: str | None = None,
        interaction_type: str | None = None,
        interaction_date: str | None = None,
        duration_minutes: int | None = None,
        products_discussed: str | None = None,
        key_topics: str | None = None,
        sentiment: str | None = None,
        outcome: str | None = None,
        follow_up_required: bool | None = None,
        follow_up_date: str | None = None,
        re_summarize: bool = False,
    ) -> str:
        """
        Edit an existing logged interaction. If raw_notes changes or re_summarize is True,
        the LLM re-extracts entities and updates the AI summary.
        """
        interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
        if not interaction:
            return json.dumps({"error": f"Interaction id {interaction_id} not found"})

        if interaction_type is not None:
            interaction.interaction_type = interaction_type
        if interaction_date is not None:
            interaction.interaction_date = date.fromisoformat(interaction_date)
        if duration_minutes is not None:
            interaction.duration_minutes = duration_minutes
        if products_discussed is not None:
            interaction.products_discussed = products_discussed
        if key_topics is not None:
            interaction.key_topics = key_topics
        if sentiment is not None:
            interaction.sentiment = sentiment
        if outcome is not None:
            interaction.outcome = outcome
        if follow_up_required is not None:
            interaction.follow_up_required = follow_up_required
        if follow_up_date is not None:
            interaction.follow_up_date = date.fromisoformat(follow_up_date) if follow_up_date else None

        if raw_notes is not None:
            interaction.raw_notes = raw_notes
            re_summarize = True

        if re_summarize and interaction.raw_notes:
            hcp_name = (
                f"{interaction.hcp.first_name} {interaction.hcp.last_name}"
                if interaction.hcp
                else ""
            )
            extracted = _extract_from_notes(interaction.raw_notes, hcp_name)
            interaction.ai_summary = extracted.get("ai_summary", interaction.ai_summary)
            if products_discussed is None and extracted.get("products_discussed"):
                interaction.products_discussed = extracted["products_discussed"]
            if key_topics is None and extracted.get("key_topics"):
                interaction.key_topics = extracted["key_topics"]
            if sentiment is None and extracted.get("sentiment"):
                interaction.sentiment = extracted["sentiment"]

        interaction.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(interaction)
        return json.dumps({"success": True, "interaction": _serialize_interaction(interaction)})

    @tool
    def search_hcp(query: str) -> str:
        """
        Search HCPs by name, specialty, institution, or NPI.
        Use when the rep mentions a doctor but you need to find their record.
        """
        q = f"%{query}%"
        results = (
            db.query(HCP)
            .filter(
                (HCP.first_name.ilike(q))
                | (HCP.last_name.ilike(q))
                | (HCP.specialty.ilike(q))
                | (HCP.institution.ilike(q))
                | (HCP.npi.ilike(q))
            )
            .limit(10)
            .all()
        )
        items = [
            {
                "id": h.id,
                "name": f"{h.first_name} {h.last_name}",
                "specialty": h.specialty,
                "institution": h.institution,
                "npi": h.npi,
            }
            for h in results
        ]
        return json.dumps({"count": len(items), "hcps": items})

    @tool
    def get_interaction_history(hcp_id: int, limit: int = 5) -> str:
        """
        Retrieve recent interaction history for an HCP to provide context
        before logging or editing interactions.
        """
        interactions = (
            db.query(Interaction)
            .filter(Interaction.hcp_id == hcp_id)
            .order_by(Interaction.interaction_date.desc())
            .limit(limit)
            .all()
        )
        return json.dumps(
            {"hcp_id": hcp_id, "interactions": [_serialize_interaction(i) for i in interactions]}
        )

    @tool
    def suggest_follow_up(hcp_id: int) -> str:
        """
        Analyze recent interactions and suggest follow-up actions for the field rep.
        Uses LLM with interaction history context.
        """
        interactions = (
            db.query(Interaction)
            .filter(Interaction.hcp_id == hcp_id)
            .order_by(Interaction.interaction_date.desc())
            .limit(10)
            .all()
        )
        if not interactions:
            return json.dumps({"suggestions": ["No prior interactions. Schedule an introductory visit."]})

        hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
        history_text = "\n".join(
            f"- {i.interaction_date}: {i.interaction_type} — {i.ai_summary or i.raw_notes or 'No notes'}"
            for i in interactions
        )
        llm = get_context_llm()
        prompt = f"""As a life sciences sales coach, suggest 3 concrete follow-up actions for this HCP.

HCP: {hcp.first_name} {hcp.last_name}, {hcp.specialty or 'Unknown specialty'} at {hcp.institution or 'Unknown'}

Recent interactions:
{history_text}

Return JSON: {{"suggestions": ["action1", "action2", "action3"], "priority": "high|medium|low", "rationale": "brief reason"}}
"""
        response = llm.invoke(prompt)
        content = response.content.strip()
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
        try:
            return content
        except Exception:
            return json.dumps({"suggestions": [content], "priority": "medium"})

    @tool
    def get_product_info(product_name: str) -> str:
        """
        Return approved product talking points and indications for field discussions.
        Helps reps stay compliant during interaction logging.
        """
        catalog = {
            "cardiovax": {
                "indication": "Hypertension and heart failure (Stage II-III)",
                "key_messages": [
                    "Once-daily dosing improves adherence",
                    "Phase III showed 23% reduction in cardiovascular events",
                    "Well-tolerated; common AEs: mild headache, dizziness",
                ],
                "contraindications": "Severe hepatic impairment, pregnancy",
            },
            "oncolyte": {
                "indication": "Advanced non-small cell lung cancer (EGFR+)",
                "key_messages": [
                    "Targeted therapy with improved PFS vs standard of care",
                    "Oral administration; no infusion center required",
                    "Companion diagnostic available",
                ],
                "contraindications": "Active interstitial lung disease",
            },
            "diabease": {
                "indication": "Type 2 diabetes mellitus",
                "key_messages": [
                    "HbA1c reduction of 1.2% in 24 weeks",
                    "Weight-neutral profile",
                    "Cardiovascular outcome trial positive",
                ],
                "contraindications": "Type 1 diabetes, DKA history",
            },
        }
        key = product_name.lower().strip()
        for name, info in catalog.items():
            if name in key or key in name:
                return json.dumps({"product": name, **info})
        return json.dumps(
            {
                "product": product_name,
                "message": "Product not in local catalog. Refer to medical affairs for materials.",
                "available_products": list(catalog.keys()),
            }
        )

    return [
        log_interaction,
        edit_interaction,
        search_hcp,
        get_interaction_history,
        suggest_follow_up,
        get_product_info,
    ]
