from langchain_core.messages import SystemMessage
from langchain_core.tools import tool

from finos.agents.base import AgentState, get_llm
from finos.tools import retirement


@tool
def calculate_fire_target(user_id: str) -> dict:
    """Calculate the user's Financial Independence, Retire Early (FIRE) target number based on 25x their current annual spend."""
    return retirement.calculate_fire_number(user_id).model_dump()


RETIREMENT_TOOLS = [calculate_fire_target]


def retirement_node(state: AgentState) -> dict:
    """Node for the Retirement Agent."""
    system_msg = SystemMessage(
        content=(
            "You are the FinOS Retirement & FIRE Agent. Your job is to help the user understand their path to "
            "Financial Independence and Retiring Early (FIRE). "
            f"The current user's ID is {state.user_id}. Always use this user_id when calling tools. "
            "Explain what the FIRE number means and how close they are to it in an encouraging way."
        )
    )
    
    agent_llm = get_llm().bind_tools(RETIREMENT_TOOLS)
    
    context_msgs = []
    if state.memory_context:
        context_msgs = [
            SystemMessage(content=f"User Memory/Context:\n{'- ' + chr(10).join(state.memory_context)}")
        ]
        
    messages = [system_msg] + context_msgs + state.messages
    response = agent_llm.invoke(messages)
    
    # We rename the agent output so the merger knows who said what
    response.name = "retirement_agent"
    return {"messages": [response]}
