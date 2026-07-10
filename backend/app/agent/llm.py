from __future__ import annotations

from langchain_groq import ChatGroq

from app.config import settings


def get_llm(model: str | None = None, temperature: float = 0.2) -> ChatGroq:
    return ChatGroq(
        api_key=settings.groq_api_key,
        model=model or settings.groq_model,
        temperature=temperature,
    )


def get_context_llm() -> ChatGroq:
    """Larger model for long-context summarization."""
    return get_llm(model=settings.groq_context_model, temperature=0.1)
