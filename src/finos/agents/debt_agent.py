"""Debt Agent."""

from decimal import Decimal

from langchain_core.messages import SystemMessage
from langchain_core.tools import tool

from finos.agents.base import AgentState, get_llm
from finos.tools import debt


@tool
def get_emis(user_id: str) -> list[dict]:
    """Fetch all active loans and upcoming EMI schedules for a user."""
    return [l.model_dump() for l in debt.get_emis(user_id)]


@tool
def amortise(loan_id: str, user_id: str) -> list[dict]:
    """Generate an amortization schedule for a specific loan."""
    return [a.model_dump() for a in debt.amortise(loan_id, user_id)]


@tool
def payoff_rank(user_id: str) -> list[dict]:
    """Rank debts by interest rate descending (avalanche method)."""
    return [r.model_dump() for r in debt.payoff_rank(user_id)]


@tool
def interest_saved(loan_id: str, user_id: str, prepayment_amount: float) -> dict:
    """Calculate total interest and time saved by a one-time prepayment."""
    return debt.interest_saved(loan_id, user_id, Decimal(str(prepayment_amount))).model_dump()


@tool
def credit_utilisation(user_id: str) -> dict:
    """Calculate overall credit card utilisation percentage."""
    return debt.credit_utilisation(user_id).model_dump()


DEBT_TOOLS = [
    get_emis,
    amortise,
    payoff_rank,
    interest_saved,
    credit_utilisation,
]

debt_llm = get_llm().bind_tools(DEBT_TOOLS)


def debt_node(state: AgentState) -> dict:
    """LangGraph node for the Debt Agent."""
    system_msg = SystemMessage(
        content=(
            "You are the FinOS Debt Agent. Your job is to help the user manage loans, "
            "credit cards, and EMIs. Suggest prepayments, analyze interest saved, and warn about high credit utilization. "
            f"The current user's ID is {state.user_id}. Always use this user_id when calling tools. "
            "Never execute actual payments. Explain in Indian context (₹, Lakhs, Crores)."
        )
    )
    
    context_msgs = []
    if state.memory_context:
        context_msgs = [
            SystemMessage(content=f"User Memory/Context:\n{'- ' + chr(10).join(state.memory_context)}")
        ]
        
    messages = [system_msg] + context_msgs + state.messages
    response = debt_llm.invoke(messages)
    
    return {
        "messages": [response],
        "agents_fired": ["debt_agent"]
    }
