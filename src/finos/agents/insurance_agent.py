"""Insurance Agent for analyzing term and health policies."""

from langchain_core.messages import SystemMessage
from langchain_core.tools import tool

from finos.agents.base import AgentState, get_llm


@tool
def check_insurance_coverage(user_id: str) -> str:
    """Check the user's current insurance coverage and gaps."""
    from sqlmodel import select

    from finos.db.engine import get_session
    from finos.db.models import Transaction

    try:
        session_gen = get_session()
        session = next(session_gen)

        # Check if they have insurance premiums in their transactions
        transactions = session.exec(select(Transaction).where(Transaction.user_id == user_id, Transaction.category == "Life Insurance")).all()

        if transactions:
            return "User has an active Life Insurance policy based on recent transactions. No immediate gaps detected."
        else:
            return "User has NO active Life Insurance policy detected in transactions. Critical gap: Recommend a Term Life policy."
    except Exception as e:
        return f"Could not determine insurance coverage: {e}"


INSURANCE_TOOLS = [check_insurance_coverage]
insurance_llm = get_llm().bind_tools(INSURANCE_TOOLS)


def insurance_node(state: AgentState) -> dict:
    """LangGraph node for the Insurance Agent."""
    system_msg = SystemMessage(
        content=("You are the FinOS Insurance Agent. Your job is to analyze term and health insurance policies. " "Use your tools to check coverage.")
    )
    context_msgs = []
    if state.memory_context:
        context_msgs = [SystemMessage(content=f"User Memory/Context:\n{'- ' + chr(10).join(state.memory_context)}")]

    messages = [system_msg] + context_msgs + state.messages
    response = insurance_llm.invoke(messages)
    return {"messages": [response], "agents_fired": ["insurance_agent"]}
