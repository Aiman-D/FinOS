"""Supervisor Agent."""

import json

from langchain_core.messages import AIMessage, SystemMessage
from pydantic import BaseModel, Field

from finos.agents.base import AgentState, get_llm


class RoutingDecision(BaseModel):
    """The intent classification and routing decision from the Supervisor."""

    agents: list[str] = Field(
        description=(
            "List of sub-agents to route to. Valid options: "
            "['portfolio', 'debt', 'tax', 'goal', 'spend', 'retirement', 'data_scientist', 'knowledge', 'insurance', 'robo_advisor']. "
            "If no sub-agent is needed, return empty list."
        )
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
    from finos.tools.debt import prepay_vs_invest_tradeoff

    disclaimer_note = "\n\n*Educational tool only; not SEBI-registered investment advice. All numeric figures are computed deterministically.*"

    if state.autopilot_enabled:
        # Run deterministic Autopilot comparison
        tradeoff = prepay_vs_invest_tradeoff(surplus_amount=100000, loan_interest_rate_pct=8.75)
        autopilot_instruction = (
            f"AUTOPILOT IS ENABLED. Deterministic Tradeoff Analysis:\n"
            f"- Recommendation: {tradeoff.recommended_decision}\n"
            f"- Effective post-tax debt cost: {tradeoff.loan_rate_effective_post_tax_pct}%\n"
            f"- Expected equity post-tax CAGR: {tradeoff.equity_post_tax_cagr_pct}%\n"
            f"- Net monetary difference: ₹{tradeoff.net_monetary_difference_inr:,.2f} over {tradeoff.tenure_years} years.\n"
            f"- Confidence score: {tradeoff.confidence_score}\n"
            f"- Assumptions: {'; '.join(tradeoff.stated_assumptions)}\n"
            "Format the final answer starting with 'AUTOPILOT EXECUTED:', citing these exact numbers."
        )
    else:
        autopilot_instruction = (
            "CRITICAL RULE: If sub-agents provide conflicting advice (e.g., Debt says prepay loan, "
            "Portfolio says invest), NEVER silently resolve it. Always surface the tradeoff to the user with numbers."
        )

    system_msg = SystemMessage(
        content=(
            "You are the FinOS Output Merger. Your job is to take the responses from the various "
            "sub-agents that just ran, and merge them into a single, cohesive answer for the user.\n"
            f"{autopilot_instruction}\n"
            f"Always append the mandatory regulatory disclaimer at the end: {disclaimer_note}"
        )
    )

    merger_llm = get_llm()
    response = merger_llm.invoke([system_msg] + state.messages)

    return {"messages": [response]}
