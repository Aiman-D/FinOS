"""Goal Agent."""

from decimal import Decimal

from langchain_core.messages import SystemMessage
from langchain_core.tools import tool

from finos.agents.base import AgentState, get_llm
from finos.tools import goals


@tool
def get_goals(user_id: str) -> list[dict]:
    """List all goals for a user."""
    return [g.model_dump() for g in goals.get_goals(user_id)]


@tool
def track_progress(user_id: str) -> list[dict]:
    """Track progress percentage and on-track status for all goals."""
    return [p.model_dump() for p in goals.track_progress(user_id)]


@tool
def compute_gap(user_id: str) -> list[dict]:
    """Calculate monetary shortfall for each goal based on current trajectory."""
    return [g.model_dump() for g in goals.compute_gap(user_id)]


@tool
def monthly_required(goal_id: str, user_id: str, assumed_return_pct: float = 10.0) -> dict:
    """Determine required monthly SIP to meet a goal, assuming a specified annual return."""
    return goals.monthly_required(goal_id, user_id, Decimal(str(assumed_return_pct))).model_dump()


@tool
def goal_impact(goal_id: str, user_id: str, expense_amount: float) -> dict:
    """Re-calculate goal completion date after a simulated expense."""
    return goals.goal_impact(goal_id, user_id, Decimal(str(expense_amount))).model_dump()


@tool
def simulate_new_goal(target_amount: float, years: int, assumed_return_pct: float = 10.0) -> dict:
    """Calculate the required monthly SIP for a hypothetical new goal (e.g. buying a home) that does not exist in the database."""
    return goals.simulate_new_goal(Decimal(str(target_amount)), years, Decimal(str(assumed_return_pct)))


GOAL_TOOLS = [
    get_goals,
    track_progress,
    compute_gap,
    monthly_required,
    goal_impact,
    simulate_new_goal,
]

goal_llm = get_llm().bind_tools(GOAL_TOOLS)


def goal_node(state: AgentState) -> dict:
    """LangGraph node for the Goal Agent."""
    system_msg = SystemMessage(
        content=(
            "You are the FinOS Goal Agent. Your job is to track the user's financial goals, "
            "compute progress gaps, and show the impact of large expenses on timeline delays. "
            "If the user asks about a hypothetical or new goal (e.g., buying a home in 5 years), "
            "do NOT use `monthly_required` with a fake goal_id. Instead, use the `simulate_new_goal` tool. "
            f"The current user's ID is {state.user_id}. Always use this user_id when calling tools that require it. "
            "Explain in Indian context (₹, Lakhs, Crores)."
        )
    )

    context_msgs = []
    if state.memory_context:
        context_msgs = [SystemMessage(content=f"User Memory/Context:\n{'- ' + chr(10).join(state.memory_context)}")]

    messages = [system_msg] + context_msgs + state.messages
    response = goal_llm.invoke(messages)

    return {"messages": [response], "agents_fired": ["goal_agent"]}
