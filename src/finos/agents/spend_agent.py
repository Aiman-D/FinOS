"""Spend Agent."""

from datetime import datetime

from langchain_core.messages import SystemMessage
from langchain_core.tools import tool

from finos.agents.base import AgentState, get_llm
from finos.tools import spend


@tool
def get_transactions(user_id: str, days: int = 30) -> list[dict]:
    """Retrieve recent transactions for a user."""
    return [t.model_dump() for t in spend.get_transactions(user_id, days)]


@tool
def detect_anomaly(user_id: str) -> list[dict]:
    """Basic Z-score or threshold-based anomaly detection on spend."""
    return [a.model_dump() for a in spend.detect_anomaly(user_id)]


@tool
def subscription_scan(user_id: str) -> list[dict]:
    """Identifies recurring merchants (potential subscriptions)."""
    return [s.model_dump() for s in spend.subscription_scan(user_id)]


@tool
def lifestyle_creep(user_id: str) -> list[dict]:
    """Analyzes trailing 3-month averages for category increases > 20%."""
    return [c.model_dump() for c in spend.lifestyle_creep(user_id)]


@tool
def category_breakdown(user_id: str, month: int, year: int) -> list[dict]:
    """Groups spend by category for a given month and year."""
    return [b.model_dump() for b in spend.category_breakdown(user_id, month, year)]


SPEND_TOOLS = [
    get_transactions,
    detect_anomaly,
    subscription_scan,
    lifestyle_creep,
    category_breakdown,
]

spend_llm = get_llm().bind_tools(SPEND_TOOLS)


def spend_node(state: AgentState) -> dict:
    """LangGraph node for the Spend Agent."""
    current_date = datetime.now().strftime("%Y-%m-%d")
    system_msg = SystemMessage(
        content=(
            "You are the FinOS Spend Agent. Your job is to analyze transactions, "
            "detect anomalies, track subscriptions, and warn about lifestyle creep. "
            f"The current user's ID is {state.user_id}. Always use this user_id when calling tools. "
            f"Today's date is {current_date}. Use this to determine relative dates (month, year). "
            "Explain in Indian context (₹, Lakhs, Crores)."
        )
    )

    context_msgs = []
    if state.memory_context:
        context_msgs = [SystemMessage(content=f"User Memory/Context:\n{'- ' + chr(10).join(state.memory_context)}")]

    messages = [system_msg] + context_msgs + state.messages
    response = spend_llm.invoke(messages)

    return {"messages": [response], "agents_fired": ["spend_agent"]}
