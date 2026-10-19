"""Base classes and utilities for FinOS agents."""

import operator
import os
from typing import Annotated, Any

from langchain_core.messages import AnyMessage
from langchain_groq import ChatGroq
from langgraph.graph.message import add_messages
from pydantic import BaseModel

from finos.agents.mock_llm import DemoChatModel


class AgentState(BaseModel):
    """The state shared across all agents in the LangGraph."""

    user_id: str
    messages: Annotated[list[AnyMessage], add_messages]
    agents_fired: Annotated[list[str], operator.add] = []

    # Context injected by memory agent
    memory_context: list[str] = []

    autopilot_enabled: bool = False


def get_llm(temperature: float = 0.0) -> Any:
    """Get the standard LLM for FinOS agents.

    Falls back automatically to high-fidelity deterministic offline DemoChatModel
    if FINOS_DEMO_MODE is set or GROQ_API_KEY is not configured or mock.
    """
    demo_mode = os.getenv("FINOS_DEMO_MODE", "").lower() in ("true", "1", "yes")
    groq_api_key = os.getenv("GROQ_API_KEY", "").strip()

    if demo_mode or not groq_api_key or groq_api_key == "mock":
        return DemoChatModel(temperature=temperature)

    try:
        return ChatGroq(
            model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
            temperature=temperature,
            max_tokens=1024,
            max_retries=3,
        )
    except Exception:
        return DemoChatModel(temperature=temperature)
