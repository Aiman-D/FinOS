"""Base classes and utilities for FinOS agents."""

from typing import Annotated

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages
from pydantic import BaseModel


class AgentState(BaseModel):
    """The state shared across all agents in the LangGraph."""

    user_id: str
    messages: Annotated[list[AnyMessage], add_messages]
    agents_fired: list[str] = []

    # Context injected by memory agent
    memory_context: list[str] = []

    autopilot_enabled: bool = False


from langchain_groq import ChatGroq

def get_llm(temperature: float = 0.0) -> ChatGroq:
    """Get the standard LLM for FinOS agents."""
    return ChatGroq(
        model="llama3-70b-8192",
        temperature=temperature,
        max_tokens=1024,
    )
