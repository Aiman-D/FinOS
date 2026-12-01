"""Supervisor Agent: routes each query to one or more of FinOS's 5 specialist sub-agents."""

import json

from langchain_core.messages import AIMessage, SystemMessage
from pydantic import BaseModel, Field

from finos.agents.base import AgentState, format_context, get_llm

SUB_AGENTS = ["portfolio", "debt", "tax", "goal", "spend"]


class RoutingDecision(BaseModel):
    """The intent classification and routing decision from the Supervisor."""

    agents: list[str] = Field(
        description=(
            f"Sub-agents to run in parallel. Valid options: {SUB_AGENTS}. "
            "Return an empty list when no specialist is needed."
        )
    )
    direct_answer: str | None = Field(
        default=None,
        description=(
            "Only for greetings, capability questions or requests that must be refused. "
            "Leave empty for questions about documents, policies or the user's past conversations."
        ),
    )


supervisor_llm = get_llm().with_structured_output(RoutingDecision)


def supervisor_node(state: AgentState) -> dict:
    """Classifies user intent and determines which sub-agents to fire."""
    system_msg = SystemMessage(
        content=(
            "You are the FinOS Supervisor Agent. Classify the user's intent and route it to one or more specialists:\n"
            "- portfolio: holdings, allocation, rebalancing, XIRR, benchmark comparison, crypto wallets\n"
            "- debt: loans, EMIs, credit cards, prepayment and payoff plans\n"
            "- tax: Indian income tax, regimes, deductions, capital gains, tax-loss harvesting\n"
            "- goal: savings goals, required SIPs, affordability of big purchases\n"
            "- spend: transactions, expense categories, recurring payments, spending anomalies\n\n"
            "Fire several agents when the question spans domains. "
            "If the question is about policies, uploaded documents or something the user said earlier, return no agents and "
            "leave direct_answer empty: it will be answered from retrieved context. "
            "Use direct_answer only for greetings, capability questions, or refusing unsafe requests "
            "(money transfers, revealing credentials, tax evasion, market predictions)."
        )
    )

    context = [SystemMessage(content=format_context(state.memory_context))] if state.memory_context else []
    decision: RoutingDecision = supervisor_llm.invoke([system_msg] + context + state.messages)

    agents = [a.lower().removesuffix("_agent") for a in decision.agents]
    agents = [a for a in dict.fromkeys(agents) if a in SUB_AGENTS]
    if not agents:
        if decision.direct_answer:
            return {"messages": [AIMessage(content=decision.direct_answer)]}
        return {"messages": [AIMessage(content=json.dumps({"route_to": ["knowledge_responder"]}), name="supervisor_routing")]}

    return {"messages": [AIMessage(content=json.dumps({"route_to": agents}), name="supervisor_routing")]}


def merger_node(state: AgentState) -> dict:
    """Merges structured outputs into a single coherent answer and surfaces conflicts."""
    from finos.tools.debt import prepay_vs_invest_tradeoff

    disclaimer_note = "\n\n*Educational tool only; not SEBI-registered investment advice. All numeric figures are computed deterministically.*"

    if state.autopilot_enabled:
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

    response = get_llm().invoke([system_msg] + state.messages)
    return {"messages": [response]}
