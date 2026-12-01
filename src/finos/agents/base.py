"""Base classes and utilities for FinOS agents.

All inference runs on a self-hosted Ollama server (Llama 3.1 by default), so no
financial data leaves the machine FinOS is deployed on.
"""

import operator
import os
from typing import Annotated, Any

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages
from pydantic import BaseModel

from finos.agents.mock_llm import DemoChatModel

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1")


class AgentState(BaseModel):
    """The state shared across all agents in the LangGraph."""

    user_id: str
    messages: Annotated[list[AnyMessage], add_messages]
    agents_fired: Annotated[list[str], operator.add] = []

    # Retrieved by the context node (pgvector memory + document RAG)
    memory_context: list[str] = []

    autopilot_enabled: bool = False


def offline_mode() -> bool:
    """True when FinOS should use the deterministic offline model (unit tests / CI without Ollama)."""
    return os.getenv("FINOS_DEMO_MODE", "").lower() in ("true", "1", "yes")


def get_llm(temperature: float = 0.0) -> Any:
    """Return the chat model used by every FinOS agent.

    Production: a local Ollama server serving Llama 3.1 (tool calling + structured output).
    Tests/CI: set FINOS_DEMO_MODE=true to use the deterministic DemoChatModel instead.
    """
    if offline_mode():
        return DemoChatModel(temperature=temperature)

    from langchain_ollama import ChatOllama

    return ChatOllama(
        model=OLLAMA_MODEL,
        base_url=OLLAMA_BASE_URL,
        temperature=temperature,
        num_predict=1024,
    )


def format_context(memory_context: list[str]) -> str:
    """Render retrieved context as a bullet list for a system prompt."""
    return "User Memory/Context:\n" + "\n".join(f"- {c}" for c in memory_context)
