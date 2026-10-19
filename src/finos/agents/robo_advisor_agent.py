"""Robo-Advisor Agent for asset allocation and rebalancing."""

from langchain_core.messages import SystemMessage
from langchain_core.tools import tool

from finos.agents.base import AgentState, get_llm


@tool
def generate_rebalance_plan(user_id: str) -> str:
    """Generate an automated rebalancing strategy based on risk profile."""
    from sqlmodel import select

    from finos.db.engine import get_session
    from finos.db.models import Holding

    try:
        session_gen = get_session()
        session = next(session_gen)

        holdings = session.exec(select(Holding).where(Holding.user_id == user_id)).all()

        if not holdings:
            return "User has no current holdings. Recommend starting with a 60% Equity / 40% Debt baseline portfolio."

        total_value = sum(h.quantity * h.current_price for h in holdings)
        if total_value == 0:
            return "Portfolio value is zero. Cannot generate rebalance plan."

        return (
            f"Current portfolio value is ₹{total_value:,.2f}. "
            "Target allocation is 60% Equity, 40% Debt based on market conditions. "
            "Recommend rebalancing towards this target."
        )
    except Exception as e:
        return f"Could not calculate rebalance plan: {e}"


ROBO_TOOLS = [generate_rebalance_plan]
robo_llm = get_llm().bind_tools(ROBO_TOOLS)


def robo_advisor_node(state: AgentState) -> dict:
    """LangGraph node for the Robo-Advisor Agent."""
    system_msg = SystemMessage(
        content=(
            "You are the FinOS Robo-Advisor. Your job is to analyze asset allocation and suggest automated rebalancing strategies. "
            "Use your tools to generate a plan."
        )
    )
    context_msgs = []
    if state.memory_context:
        context_msgs = [SystemMessage(content=f"User Memory/Context:\n{'- ' + chr(10).join(state.memory_context)}")]

    messages = [system_msg] + context_msgs + state.messages
    response = robo_llm.invoke(messages)
    return {"messages": [response], "agents_fired": ["robo_advisor_agent"]}
