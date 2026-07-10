from __future__ import annotations

import json
from typing import Annotated, TypedDict

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langgraph.graph import END, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from sqlalchemy.orm import Session

from app.agent.llm import get_llm
from app.agent.tools import create_tools

SYSTEM_PROMPT = """You are an AI assistant for pharmaceutical field representatives using an HCP CRM.

Your role:
- Help reps log interactions with Healthcare Professionals (HCPs) via natural conversation
- Search for HCP records, retrieve interaction history, and suggest follow-ups
- Extract structured data from free-text notes using your tools
- Stay compliant: use get_product_info for approved messaging; never invent clinical claims

Workflow for logging:
1. If HCP is unknown, use search_hcp to find them
2. Optionally use get_interaction_history for context
3. Use log_interaction with the rep's notes — the tool handles summarization
4. Confirm what was logged and mention any follow-up flags

For edits, use edit_interaction with the interaction_id.

Be concise, professional, and field-rep friendly."""


class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    last_interaction_id: int | None
    tool_results: list[dict]


def build_agent_graph(db: Session, logged_by: str = "field_rep"):
    tools = create_tools(db, logged_by=logged_by, source="chat")
    llm = get_llm().bind_tools(tools)

    def agent_node(state: AgentState) -> dict:
        messages = [SystemMessage(content=SYSTEM_PROMPT)] + state["messages"]
        response = llm.invoke(messages)
        return {"messages": [response]}

    def should_continue(state: AgentState) -> str:
        last = state["messages"][-1]
        if isinstance(last, AIMessage) and last.tool_calls:
            return "tools"
        return END

    def extract_metadata(state: AgentState) -> dict:
        interaction_id = None
        tool_results = []
        for msg in state["messages"]:
            if isinstance(msg, ToolMessage):
                try:
                    data = json.loads(msg.content)
                    tool_results.append(data)
                    if data.get("success") and data.get("interaction"):
                        interaction_id = data["interaction"].get("id")
                except (json.JSONDecodeError, TypeError):
                    pass
        return {"last_interaction_id": interaction_id, "tool_results": tool_results}

    tool_node = ToolNode(tools)

    graph = StateGraph(AgentState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", tool_node)
    graph.add_node("extract", extract_metadata)
    graph.set_entry_point("agent")
    graph.add_conditional_edges("agent", should_continue, {"tools": "tools", END: "extract"})
    graph.add_edge("tools", "agent")
    graph.add_edge("extract", END)

    return graph.compile()


def messages_from_request(messages: list[dict]) -> list[BaseMessage]:
    result = []
    for m in messages:
        if m["role"] == "user":
            result.append(HumanMessage(content=m["content"]))
        elif m["role"] == "assistant":
            result.append(AIMessage(content=m["content"]))
        elif m["role"] == "system":
            result.append(SystemMessage(content=m["content"]))
    return result
