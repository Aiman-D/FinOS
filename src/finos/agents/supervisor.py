"""Supervisor Agent."""

import json

from langchain_core.messages import AIMessage, SystemMessage
from pydantic import BaseModel, Field

from finos.agents.base import AgentState, get_llm


class RoutingDecision(BaseModel):
    """The intent classification and routing decision from the Supervisor."""

    agents: list[str] = Field(
        description="List of sub-agents to route to. Valid options: ['portfolio', 'debt', 'tax', 'goal', 'spend', 'retirement', 'data_scientist', 'knowledge', 'insurance', 'robo_advisor']. "
        "If no sub-agent is needed, return empty list."
    )
    direct_answer: str | None = Field(description="If no sub-agents are needed, provide the direct answer to the user.")


supervisor_llm = get_llm().with_structured_output(RoutingDecision)


def supervisor_node(state: AgentState) -> dict:
    """Classifies user intent and determines which sub-agents to fire."""
    system_msg = SystemMessage(
        content=(
            "You are the FinOS Supervisor Agent. Your job is to classify the user's intent "
            "and route their query to one or more of the specialized sub-agents: "
            "[portfolio, debt, tax, goal, spend, retirement, data_scientist, knowledge, insurance, robo_advisor].\n\n"
            "If the user asks about internal policies, uploaded documents, limits, security, or general financial rules, route to 'knowledge'.\n"
            "If the user needs raw mathematical calculations, CSV analysis, or complex Python execution, route to 'data_scientist'.\n"
            "If the user asks a general question not requiring sub-agents, provide a direct_answer. "
            "Otherwise, return the list of agents to fire in parallel."
        )
    )

    # We only care about the latest human message for routing to prevent infinite loops
    # Or we can look at the whole conversation.
    messages = [system_msg] + state.messages

    decision: RoutingDecision = supervisor_llm.invoke(messages)

    if not decision.agents:
        # Provide direct answer
        return {"messages": [AIMessage(content=decision.direct_answer or "I couldn't determine how to help with that.")]}

    # We store the routing decision as an AIMessage so the router function can read it
    # We use a special prefix or just JSON dump it
    content = json.dumps({"route_to": decision.agents})
    return {"messages": [AIMessage(content=content, name="supervisor_routing")]}


def merger_node(state: AgentState) -> dict:
    """Merges structured outputs into a single coherent answer and surfaces conflicts."""
    autopilot_instruction = (
        (
            "AUTOPILOT IS ENABLED. If sub-agents provide conflicting advice (e.g. Debt vs Portfolio), "
            "do NOT ask the user. You must autonomously evaluate the mathematical maximum (e.g., yield > debt cost) "
            "and output the final execution decision starting with 'AUTOPILOT EXECUTED:'."
        )
        if state.autopilot_enabled
        else (
            "CRITICAL RULE: If sub-agents provide conflicting advice (e.g., Debt says prepay loan, "
            "Portfolio says invest), NEVER silently resolve it. Always surface the tradeoff to the user."
        )
    )

    system_msg = SystemMessage(
        content=(
            "You are the FinOS Output Merger. Your job is to take the responses from the various "
            "sub-agents that just ran, and merge them into a single, cohesive answer for the user.\n"
            f"{autopilot_instruction}"
        )
    )

    # In LangGraph, the state.messages will contain the outputs of all the sub-agents that ran in parallel
    merger_llm = get_llm()
    response = merger_llm.invoke([system_msg] + state.messages)

    return {"messages": [response]}
