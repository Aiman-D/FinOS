"""Base classes and utilities for FinOS agents."""

from typing import Annotated

from langchain_anthropic import ChatAnthropic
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


def get_llm(temperature: float = 0.0) -> ChatAnthropic:
    """Get the standard LLM for FinOS agents."""
    # We use Claude 3 Haiku for sub-agents and Sonnet/Opus for Supervisor typically,
    # but we'll default to Sonnet here for the skeleton.
    return ChatAnthropic(
        model_name="claude-3-5-sonnet-20240620",
        temperature=temperature,
        max_tokens=1024,
    )
